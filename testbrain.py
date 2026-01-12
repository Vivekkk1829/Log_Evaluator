# test_brain.py
import asyncio
from dotenv import load_dotenv
import os

# 1. Load Environment Variables
load_dotenv()

# Check Keys
print(f"🔑 Gemini Key Found: {'Yes' if os.getenv('GEMINI_API_KEY') else 'NO ❌'}")
print(f"🌲 Pinecone Key Found: {'Yes' if os.getenv('PINECONE_API_KEY') else 'NO ❌'}")

# 2. Import your AI Chain
try:
    from app.ai import run_analysis_chain
except ImportError as e:
    print(f"❌ Import Error: {e}")
    exit()

# 3. Test Run
async def main():
    print("\n🧠 Testing Gemini Connection...")
    
    data = {
        "project": "TEST-PROJECT",
        "service": "TEST-SERVICE",
        "error": "Test Error: Connection Refused",
        "count": 5
    }
    
    # Run the chain directly
    result = await run_analysis_chain(data, history_text="No history.")
    
    if result:
        print("\n✅ SUCCESS! Gemini replied:")
        print(result)
    else:
        print("\n❌ FAILURE. The AI returned None. Check the error logs above.")

if __name__ == "__main__":
    asyncio.run(main())