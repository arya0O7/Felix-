import asyncio
from omnitrader.data.openbb_adapter import OpenBBAdapter

def test_openbb():
    adapter = OpenBBAdapter()
    if not adapter._available:
        print("❌ OpenBB adapter reports unavailable.")
        return
    
    print("✅ OpenBB adapter initialized.")
    print("Fetching AAPL equity price history...")
    
    try:
        df = adapter.equity_price_history("AAPL")
        if df.empty:
            print("❌ Failed to fetch data, returned empty DataFrame.")
        else:
            print(f"✅ Success! Fetched {len(df)} rows.")
            print(df.tail())
    except Exception as e:
        print(f"❌ Error during fetch: {e}")

if __name__ == "__main__":
    test_openbb()
