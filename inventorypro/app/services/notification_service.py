from datetime import datetime


def notify_low_stock(product_id: int, product_name: str, sku: str, current_stock: int, min_stock_level: int):
    """ფონური დავალება — დაბალი მარაგის შეტყობინება."""
    print("=" * 60)
    print("⚠ დაბალი მარაგის გაფრთხილება!")
    print(f"დრო: {datetime.now()}")
    print(f"პროდუქტი: {product_name} (SKU: {sku}, ID: {product_id})")
    print(f"მიმდინარე მარაგი: {current_stock}")
    print(f"მინიმალური ზღვარი: {min_stock_level}")
    print("=" * 60)
