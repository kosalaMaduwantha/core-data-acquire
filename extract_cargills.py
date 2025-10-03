import asyncio
from playwright.async_api import async_playwright
import aiofiles

async def get_initial_cookies():
    """
    Browse cargillsonline.com and capture initial cookies set by the site
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        
        page = await context.new_page()
        
        try:
            # Navigate to the website
            print("Navigating to https://cargillsonline.com...")
            response = await page.goto("https://cargillsonline.com/Product/Vegetables?IC=MjM=&NC=VmVnZXRhYmxlcw==", wait_until="networkidle")
            
            print(f"Response status: {response.status}")
            cookies = await context.cookies()
            
            # Display cookies
            print(f"\nTotal cookies set: {len(cookies)}")
            print("\n" + "="*60)
            print("COOKIES:")
            print("="*60)
            
            for cookie in cookies:
                print(f"\nName: {cookie['name']}")
                print(f"Value: {cookie['value']}")
                print(f"Domain: {cookie['domain']}")
                print(f"Path: {cookie['path']}")
                print(f"Secure: {cookie['secure']}")
                print(f"HttpOnly: {cookie['httpOnly']}")
                print(f"SameSite: {cookie.get('sameSite', 'None')}")
                print("-" * 40)
            
            cookie_string = "; ".join([f"{cookie['name']}={cookie['value']}" for cookie in cookies])

            print(f"\nConcatenated Cookie String:\n{cookie_string}")
            async with aiofiles.open('cookies.txt', 'w') as f:
                await f.write(cookie_string)
            print("\nConcatenated cookie string saved to 'cookies.txt'")
            
            if cookies:
                print(f"\n✓ Successfully retrieved {len(cookies)} cookies")
            else:
                print("\n✗ Failed to retrieve cookies")
            
            return cookies
            
        except Exception as e:
            print(f"Error occurred: {str(e)}")
            return None
            
        finally:
            # Clean up
            await context.close()
            await browser.close()

async def get_data():
    # read cookies from file
    try:
        async with aiofiles.open('cookies.txt', 'r') as f:
            cookies = await f.read()
    except FileNotFoundError:
        cookies = await get_initial_cookies()
    print(f"Cookies from file: {cookies}")
    print(f"Cookies type: {type(cookies)}")

async def main():
    await get_data()

if __name__ == "__main__":
    asyncio.run(main())