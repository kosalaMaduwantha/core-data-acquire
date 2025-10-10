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
            return cookie_string
            
        except Exception as e:
            logger.error(f"Error occurred: {str(e)}")
            return None
            
        finally:
            await context.close()
            await browser.close()

def invoke(
    cookies: str = None, 
    url: str = None,
    param_payload: dict = None,
    referrer: str = None
):
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/json;charset=UTF-8',
        'origin': 'https://cargillsonline.com',
        'priority': 'u=1, i',
        'referer': referrer,
        'sec-ch-ua': '"Not=A?Brand";v="24", "Chromium";v="140"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Linux"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
        'Cookie': cookies
    }
    response = requests.post(url, headers=headers, data=json.dumps(param_payload))
    return response.json()

def store_data(data, filename='cargills_data.json'):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)
    

async def get_data_async():
    # read request configs
    try:
        async with aiofiles.open('data_extractors/configs/request_configs/cargills.json', 'r') as f:
            request_configs = json.loads(await f.read())
    except FileNotFoundError:
        logger.error("Request config file not found.")
        return
    # read cookies from file
    try:
        async with aiofiles.open('data_extractors/configs/cookies/cargills.txt', 'r') as f:
            cookies = await f.read()
    except FileNotFoundError:
        cookies = await get_initial_cookies(
            url="https://cargillsonline.com/Product/Vegetables?IC=MjM=&NC=VmVnZXRhYmxlcw=="
        )
    for key, value in request_configs.get("categories", {}).items():
        param_payload = {
            "CategoryId": value.get("category_id", ""),
            "Search": "",
            "Filter": value.get("filter", ""),
            "PageIndex": request_configs.get("page_index", 1),
            "PageSize": request_configs.get("page_size", 10000),
            "BannerId": "",
            "SectionId": "",
            "CollectionId": "",
            "SectionType": "",
            "DataType": "",
            "SubCatId": "-1",
            "PromoId": ""
        }
        data = invoke(
            cookies, 
            url=request_configs.get("main_data_url"), 
            param_payload=param_payload,
            referrer=value.get("referrer")
        )
        store_data(data, filename=f'data_extractors/data/cargills/{key}.json')
    
async def main():
    await get_data_async()

if __name__ == "__main__":
    asyncio.run(main())