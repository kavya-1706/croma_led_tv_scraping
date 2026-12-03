# CROMA- LED TV scraping and database connectivity

# imports
import requests
from scrapy import Selector
from pymongo import MongoClient
from datetime import datetime

url="https://www.croma.com"
api_url="https://api.croma.com/searchservices/v1/category/997"
mongodb="mongodb://localhost:27017"
params={"query": ":relevance:delivery_mode:Home Delivery:SG-TelevisionScreenSpecifications-Type:LED",
    "fields": "FULL",
    "channel": "WEB",
    "channelCode": "400049"}

relevant_fields=["Screen Size in Inches",
    "Screen Size in CM","Display Type","Display Resolution",
    "Screen Resolution","Refresh Rate","Television Type","Model Year","OS Type",
    "Wi-Fi Supported","Bluetooth Supported","Number Of HDMI Ports","Number Of USB Ports",
    "Speaker Capacity","Audio Technology", "Energy Efficiency (Star Rating)",
    "Warranty on Main Product","Dimensions In CM (WxDxH)",
    "Product Dimensions in CM (W x D x H)"
]

# logging-
def log(message):
    timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line=f"[{timestamp}] {message}"
    print(line) 
    with open("logs.txt", "a",encoding="utf-8") as f:
        f.write(line+"\n")


# scrape all products 
def get_products():
   
    all_items=[]
    #  how many pages there are
    parameters=params.copy()
    parameters["currentPage"]=0

    response=requests.get(api_url,params=parameters, timeout=30)
    response.raise_for_status()
    data =response.json()
    total_pages=data["pagination"]["totalPages"]
    all_items.extend(data["products"])
    #first page
    print("Page 0:", len(data["products"]),"products")

    # remaining pages
    for page in range(1, total_pages):
        parameters["currentPage"]=page
        response=requests.get(api_url,params=parameters, timeout=30)
        response.raise_for_status()
        page_data=response.json()
        page_items =page_data["products"]
        all_items.extend(page_items)
        print("Page", page, ":", len(page_items), "products")

    # relevant fields
    products=[]
    for rank, item in enumerate(all_items, start=1):
        quick_view =item.get("quickViewDesc") or ""
        details=Selector(text=quick_view).css("li::text").getall()
        relative_url = item.get("url")

        product={
            "product_id": item.get("code"),
            "catalog_rank": rank,
            "product_name": item.get("name"),
            "brand": item.get("manufacturer"),
            "current_price": (item.get("price") or {}).get("formattedValue"),
            "old_price": (item.get("mrp") or {}).get("formattedValue"),
            "discount": item.get("discountValue"),
            "rating": item.get("averageRating"),
            "number_of_ratings": item.get("numberOfRatings"),
            "emi_offer": item.get("productMessage"),
            "product_url": url + relative_url if relative_url else None,
            "other_details": details}

        products.append(product)
    print("Total products collected:", len(products))

    return products


# inside each product page- overview and specifications
def add_details(products):
    for number, product in enumerate(products, start=1):
        product_url=product.get("product_url")
        
        if not product_url:
            log(f"WARNING: Product {number} has no URL")
            print(number, "- no product URL")
            continue

        print(number, "/", len(products), "-", product["product_name"])
        try:
            response=requests.get(product_url, timeout=30)
            response.raise_for_status()

            selector =Selector(text=response.text)

            # Overview
            overview_parts=selector.css("#overview_inner_container p ::text").getall()
            overview=" ".join(part.strip() for part in overview_parts if part.strip())
            if overview:
                product["product_description"] = overview

            
            # Specifications
            all_specs ={}
            rows=selector.css("#specification_container ul.cp-specification-spec-info")

            for row in rows:
                # field's name- title
                field =row.css("li.cp-specification-spec-title h4::text").get()
                # field's value- details
                value_parts=row.css("li.cp-specification-spec-details ::text" ).getall()
                value=" ".join(part.strip() for part in value_parts if part.strip())

                if field:
                    all_specs[field.strip()]=value or None

            if all_specs:
                product["specifications"]={
                    field: all_specs.get(field)
                    for field in relevant_fields}

            log(f"Product {number}/{len(products)} scraped: {product['product_name']}")

        except requests.exceptions.RequestException as error:
            log(f"ERROR: Product {number}/{len(products)} failed: {error}")
            print("Could not fetch:", product_url)
            print("Error:", error)

    return products

# insert/update products into mongodb
def save_products(products):
    client=MongoClient(mongodb, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    collection=client["croma"]["led_tvs"]

    # unique product id
    collection.create_index("product_id", unique=True)

    inserted=0
    updated=0

    for product in products:
        product_id=product.get("product_id")

        if not product_id:
            print("not adding- product without ID:", product.get("product_name"))
            continue

        product_data ={
            key: value for key, value in product.items() if key != "_id"}

        result=collection.update_one(
            {"product_id": product_id},
            {"$set": product_data},
            upsert=True
        )

        if result.upserted_id:
            inserted += 1
        else:
            updated += 1
    
    print("Inserted:", inserted)
    print("Existing products matched:", updated)
    print("Total in MongoDB:", collection.count_documents({}))
    log(f"MongoDB: {inserted} inserted, {updated} existing products matched")

    client.close()

if __name__ == "__main__":
    try:
        products = get_products()
        products = add_details(products)
        save_products(products)
    except requests.exceptions.RequestException as error:
        print("Could not open the listing page.")
        log(f"ERROR: Could not open the listing page: {error}.")