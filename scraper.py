import requests
import json
from datetime import datetime, timezone
from database import SessionLocal, Platform, Product, PriceHistory
from sqlalchemy.exc import SQLAlchemyError

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

CAT_NAMES = {
    "electronics": "Elektronika",
    "phones": "Telefonlar",
    "computers": "Kompyuterlar",
    "real-estate": "Ko\"chmas mulk",
    "cars": "Avtomobillar",
    "fashion": "Kiyim",
    "kids": "Bolalar",
    "sport": "Sport",
    "home-and-garden": "Uy va bog\"",
    "animals": "Hayvonlar",
    "jobs": "Ish",
    "services": "Xizmatlar",
    "free": "Bepul",
}

def parse_item(item):
    narxi = 0
    narx_label = ""
    holat = ""
    brend = ""
    
    for p in item.get("params", []):
        key = p.get("key", "")
        val = p.get("value", {})
        
        if key == "price" and isinstance(val, dict):
            narxi = val.get("converted_value") or val.get("value") or 0
            narx_label = val.get("label", "")
        elif key == "state":
            holat = val.get("label", "") if isinstance(val, dict) else ""
        elif "manufacturer" in key or "brand" in key:
            brend = val.get("label", "") if isinstance(val, dict) else ""
    
    cat_obj = item.get("category", {})
    cat_type = cat_obj.get("type", "")
    cat_id = cat_obj.get("id", 0)
    kategoriya = CAT_NAMES.get(cat_type, cat_type or "Boshqa")
    
    photos = item.get("photos", [])
    rasm = ""
    if photos and photos[0]:
        link = photos[0].get("link", "")
        if link:
            rasm = link.replace("{width}", "300").replace("{height}", "300")
    
    posted_at_str = item.get("created_at", "")
    # Ensure date parsing is safe
    try:
        posted_date = datetime.strptime(posted_at_str[:10], "%Y-%m-%d")
    except (ValueError, TypeError):
        posted_date = datetime.now(timezone.utc)

    return {
        "nomi": item.get("title", ""),
        "narxi": int(narxi) if narxi else 0,
        "narx_label": narx_label,
        "kategoriya": kategoriya,
        "cat_id": cat_id,
        "shahar": item.get("location", {}).get("city", {}).get("name", ""),
        "holati": holat,
        "brend": brend,
        "posted_date": posted_date,
        "url": item.get("url", ""),
        "marketplace_product_id": str(item.get("id", "")),
        "rasm": rasm,
    }

def scrape_olx_to_db(query="telefon", pages=5):
    db = SessionLocal()
    new_products_count = 0
    updated_products_count = 0
    price_changes_count = 0
    try:
        olx_platform = db.query(Platform).filter(Platform.name == "OLX").first()
        if not olx_platform:
            olx_platform = Platform(name="OLX", base_url="https://www.olx.uz", api_url="https://www.olx.uz/api/v1/offers/")
            db.add(olx_platform)
            db.commit()
            db.refresh(olx_platform)
        
        for page in range(1, pages + 1):
            url = f"https://www.olx.uz/api/v1/offers/?query={query}&limit=20&offset={(page-1)*20}"
            print(f"Sahifa {page}...")
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                r.raise_for_status() # Raise an HTTPError for bad responses (4xx or 5xx)
                items = r.json().get("data", [])
                
                for item in items:
                    parsed_data = parse_item(item)
                    
                    product = db.query(Product).filter(
                        Product.marketplace_product_id == parsed_data["marketplace_product_id"],
                        Product.platform_id == olx_platform.id
                    ).first()

                    if product:
                        # Update existing product
                        changed = False
                        if product.name != parsed_data["nomi"]:
                            product.name = parsed_data["nomi"]
                            changed = True
                        if product.category != parsed_data["kategoriya"]:
                            product.category = parsed_data["kategoriya"]
                            changed = True
                        if product.city != parsed_data["shahar"]:
                            product.city = parsed_data["shahar"]
                            changed = True
                        if product.status != parsed_data["holati"]:
                            product.status = parsed_data["holati"]
                            changed = True
                        if product.brand != parsed_data["brend"]:
                            product.brand = parsed_data["brend"]
                            changed = True
                        if product.url != parsed_data["url"]:
                            product.url = parsed_data["url"]
                            changed = True
                        if product.image_url != parsed_data["rasm"]:
                            product.image_url = parsed_data["rasm"]
                            changed = True
                        
                        # Check for price change
                        last_price_entry = db.query(PriceHistory).filter(PriceHistory.product_id == product.id).order_by(PriceHistory.recorded_date.desc()).first()
                        if not last_price_entry or last_price_entry.price != parsed_data["narxi"]:
                            new_price_history = PriceHistory(
                                product_id=product.id,
                                price=parsed_data["narxi"],
                                price_label=parsed_data["narx_label"],
                                recorded_date=datetime.now(timezone.utc)
                            )
                            db.add(new_price_history)
                            price_changes_count += 1
                            changed = True
                        
                        if changed:
                            product.last_updated = datetime.now(timezone.utc)
                            updated_products_count += 1
                        
                    else:
                        # Create new product
                        new_product = Product(
                            marketplace_product_id=parsed_data["marketplace_product_id"],
                            platform_id=olx_platform.id,
                            name=parsed_data["nomi"],
                            category=parsed_data["kategoriya"],
                            category_id=parsed_data["cat_id"],
                            city=parsed_data["shahar"],
                            status=parsed_data["holati"],
                            brand=parsed_data["brend"],
                            posted_date=parsed_data["posted_date"],
                            url=parsed_data["url"],
                            image_url=parsed_data["rasm"],
                            last_updated=datetime.now(timezone.utc)
                        )
                        db.add(new_product)
                        db.flush() # To get the new_product.id for PriceHistory
                        
                        new_price_history = PriceHistory(
                            product_id=new_product.id,
                            price=parsed_data["narxi"],
                            price_label=parsed_data["narx_label"],
                            recorded_date=datetime.now(timezone.utc)
                        )
                        db.add(new_price_history)
                        new_products_count += 1
                    
                    narx = f"{parsed_data["narxi"]:,}" if parsed_data["narxi"] > 0 else "—"
                    print(f"  ✓ {parsed_data["nomi"][:35]} | {narx} | {parsed_data["shahar"]} | {parsed_data["kategoriya"]}")
                
                db.commit() # Commit after each page successfully processed

            except requests.exceptions.RequestException as e:
                print(f"  Tarmoq yoki API xatosi sahifa {page}: {e}")
                db.rollback() # Rollback changes for this page if there's a request error
            except json.JSONDecodeError as e:
                print(f"  JSON parse xatosi sahifa {page}: {e}")
                db.rollback()
            except SQLAlchemyError as e:
                print(f"  Ma'lumotlar bazasi xatosi sahifa {page}: {e}")
                db.rollback()
            except Exception as e:
                print(f"  Kutilmagan xato sahifa {page}: {e}")
                db.rollback()
    except Exception as e:
        print(f"Umumiy xato: {e}")
        db.rollback()
    finally:
        db.close()
    
    print(f"\n{'='*50}")
    print(f"Scraping tugadi. Yangi e'lonlar: {new_products_count}, Yangilanganlar: {updated_products_count}, Narx o'zgarishlari: {price_changes_count}")

if __name__ == "__main__":
    scrape_olx_to_db("telefon", pages=2) # Scrape fewer pages for initial testing
