import asyncio
from playwright.async_api import async_playwright
import aiofiles
import requests
import json
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

async def get_initial_cookies(url: str):
    """
    Browse cargillsonline.com and capture initial cookies set by the site
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        
        page = await context.new_page()
        
        try:
            logger.info(f"Navigating to {url}...")
            await page.goto(url, wait_until="networkidle")
            cookies = await context.cookies()
            
            logger.info(f"\nTotal cookies set: {len(cookies)}")
            cookie_string = "; ".join([f"{cookie['name']}={cookie['value']}" 
                                       for cookie in cookies])
            async with aiofiles.open(
                'data_extractors/configs/cookies/cargills.txt', 
                'w') as f:
                await f.write(cookie_string)
            logger.info(
                "cookie string saved to 'data_extractors/configs/cookies/cargills.txt'")
            return cookies
            
        except Exception as e:
            logger.error(f"Error occurred: {str(e)}")
            return None
            
        finally:
            await context.close()
            await browser.close()

def invoke(cookies: str = None):
    url = 'https://cargillsonline.com/Web/GetMenuCategoryItemsPagingV3/'
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/json;charset=UTF-8',
        'origin': 'https://cargillsonline.com',
        'priority': 'u=1, i',
        'referer': 'https://cargillsonline.com/Product/Vegetables?IC=MjM=&NC=VmVnZXRhYmxlcw==',
        'sec-ch-ua': '"Not=A?Brand";v="24", "Chromium";v="140"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Linux"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
        'Cookie': cookies
    }
    data = {
        "CategoryId": "MjM=",
        "Search": "",
        "Filter": "Wwzpa2LygAJqAK1uM94i8A==",
        "PageIndex": 1,
        "PageSize": 10000,
        "BannerId": "",
        "SectionId": "",
        "CollectionId": "",
        "SectionType": "",
        "DataType": "",
        "SubCatId": "-1",
        "PromoId": ""
    }

    response = requests.post(url, headers=headers, data=json.dumps(data))
    return response.json()

async def get_data_async():
    # read cookies from file
    try:
        async with aiofiles.open('data_extractors/configs/cookies/cargills.txt', 'r') as f:
            cookies = await f.read()
    except FileNotFoundError:
        cookies = await get_initial_cookies(
            url="https://cargillsonline.com/Product/Vegetables?IC=MjM=&NC=VmVnZXRhYmxlcw=="
        )
    # get data from the API
    data = invoke(cookies)
    print(json.dumps(data, indent=4))
    
async def main():
    await get_data_async()

# Example usage
if __name__ == "__main__":
    asyncio.run(main())