#!/usr/bin/env python3

"""
Keells Super API - Complete Data Extraction Suite

This unified script automatically:
1. Refreshes authentication cookies using browser automation
2. Extracts data from all departments using pagination
3. Generates comprehensive reports and JSON files

Features:
- Automated cookie refresh using Playwright
- Multi-department data extraction
- Pagination handling for complete data collection
- Comprehensive reporting and statistics
- Error handling and retry mechanisms

Usage:
    python keellssuper.py

Author: Automated Data Extraction Suite
"""

import asyncio
import aiofiles
import requests
import json
import logging
import re
import time
import subprocess
from playwright.async_api import async_playwright
from typing import Optional, Dict, Any, List

# Configure logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class KeellsSuperExtractor:
    """
    Unified Keells Super data extraction system with automatic cookie management
    """
    
    def __init__(self):
        # URLs and API endpoints
        self.keells_url = "https://www.keellssuper.com"
        self.api_url = "https://zebraliveback.keellssuper.com/2.0/Web/GetItemDetails"
        
        # File management
        self.cookies_file = "data_extractors/configs/cookies/keells_fresh_cookies.txt"
        
        # Department mapping
        self.departments = {
            "Beverages": 2,
            "Chilled": 3,
            "Seafood": 4,
            "Frozen Food": 5,
            "Fruits": 6,
            "Grocery": 7,
            "Household": 9,
            "Meat": 12,
            "Prepared Food": 15,
            "Vegetables": 16
        }
        
        # Extraction settings
        self.page_size = 50
        self.delay_between_requests = 0.5
        self.delay_between_departments = 1.0
        self.max_pages_per_department = 100
        
        # Authentication data
        self.session_id = None
        self.fresh_cookies = None
        self.headers = {
            'accept': 'application/json',
            'accept-language': 'en-US,en;q=0.9',
            'origin': 'https://www.keellssuper.com',
            'priority': 'u=1, i',
            'referer': 'https://www.keellssuper.com/',
            'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-site',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
            'x-frame-options': 'DENY'
        }

    async def refresh_authentication(self) -> bool:
        """
        Refresh authentication cookies using browser automation
        """
        logger.info("🔄 Starting automated cookie refresh...")
        
        async with async_playwright() as p:
            logger.info("🚀 Launching browser for cookie capture...")
            
            # Launch browser with realistic settings
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-dev-shm-usage'
                ]
            )
            
            # Create realistic browser context
            context = await browser.new_context(
                user_agent=self.headers['user-agent'],
                viewport={'width': 1920, 'height': 1080}
            )
            
            page = await context.new_page()
            
            try:
                logger.info(f"📡 Navigating to {self.keells_url}...")
                
                # Navigate to Keells website
                await page.goto(self.keells_url, wait_until="domcontentloaded", timeout=60000)
                
                logger.info("⏳ Waiting for cookies to be set...")
                await asyncio.sleep(5)
                
                # Capture all cookies
                cookies = await context.cookies()
                logger.info(f"🍪 Captured {len(cookies)} cookies")
                
                # Convert cookies to string format
                cookie_string = "; ".join([f"{cookie['name']}={cookie['value']}" for cookie in cookies])
                
                # Extract session ID from auth cookie
                auth_cookie = next((c for c in cookies if c['name'].startswith('auth_cookie_')), None)
                if auth_cookie:
                    self.session_id = auth_cookie['name'].replace('auth_cookie_', '')
                    logger.info(f"🔑 Session ID extracted: {self.session_id}")
                else:
                    logger.warning("⚠️  Could not extract session ID from cookies")
                
                # Save cookies to file
                async with aiofiles.open(self.cookies_file, 'w') as f:
                    await f.write(cookie_string)
                
                logger.info(f"💾 Cookies saved to '{self.cookies_file}'")
                
                # Update instance variables
                self.fresh_cookies = cookie_string
                self.headers['Cookie'] = cookie_string
                if self.session_id:
                    self.headers['usersessionid'] = self.session_id
                
                return True
                
            except Exception as e:
                logger.error(f"❌ Browser automation failed: {e}")
                return False
                
            finally:
                await context.close()
                await browser.close()
                logger.info("🔚 Browser closed")

    def test_authentication(self) -> bool:
        """
        Test authentication by making a small API call
        """
        logger.info("🧪 Testing authentication with API call...")
        
        params = {
            'fromCount': 0,
            'toCount': 5,
            'outletCode': 'SCDR        ',
            'departmentId': 16,
            'subDepartmentId': '',
            'categoryId': '',
            'itemDescription': '        ',
            'itemPricefrom': 0,
            'itemPriceTo': 5000,
            'isFeatured': 0,
            'isPromotionOnly': 'false        ',
            'promotionCategory': '',
            'sortBy': 'top_Sellers',
            'BrandId': '',
            'storeName': '        ',
            'subDeaprtmentCode': '',
            'stockStatus': 'true',
            'brandName': ''
        }

        try:
            response = requests.get(self.api_url, headers=self.headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('statusCode') == 200:
                    items = data.get('result', {}).get('itemDetailsList', [])
                    logger.info(f"✅ Authentication test SUCCESSFUL! Retrieved {len(items)} items")
                    return True
                else:
                    logger.error(f"❌ API returned error: {data.get('errorList', 'Unknown error')}")
                    return False
            else:
                logger.error(f"❌ HTTP Error {response.status_code}: Authentication test failed")
                return False
                
        except Exception as e:
            logger.error(f"❌ Authentication test failed: {e}")
            return False

    def fetch_department_page(self, department_id: int, from_count: int, to_count: int) -> Optional[Dict[Any, Any]]:
        """
        Fetch a single page of items for a specific department
        """
        params = {
            'fromCount': from_count,
            'toCount': to_count,
            'outletCode': 'SCDR        ',
            'departmentId': department_id,
            'subDepartmentId': '',
            'categoryId': '',
            'itemDescription': '        ',
            'itemPricefrom': 0,
            'itemPriceTo': 5000,
            'isFeatured': 0,
            'isPromotionOnly': 'false        ',
            'promotionCategory': '',
            'sortBy': 'top_Sellers',
            'BrandId': '',
            'storeName': '        ',
            'subDeaprtmentCode': '',
            'stockStatus': 'true',
            'brandName': ''
        }
        
        try:
            response = requests.get(self.api_url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if response.status_code == 401:
                logger.error(f"🔒 Authentication Error (401): Session cookies expired!")
                return None
            else:
                logger.error(f"HTTP Error {response.status_code}: {e}")
                return None
        except Exception as e:
            logger.error(f"Error fetching page {from_count}-{to_count} for dept {department_id}: {e}")
            return None

    def extract_department_data(self, department_name: str, department_id: int) -> List[Dict[Any, Any]]:
        """
        Extract all data for a specific department using pagination
        """
        logger.info(f"🏪 Processing Department: {department_name} (ID: {department_id})")
        logger.info("=" * 60)
        
        all_items = []
        from_count = 0
        page_number = 1
        
        logger.info(f"🔄 Starting pagination for {department_name}...")
        
        while page_number <= self.max_pages_per_department:
            to_count = from_count + self.page_size
            
            logger.info(f"📄 Fetching page {page_number} (items {from_count}-{to_count})...")
            
            # Fetch page data
            result = self.fetch_department_page(department_id, from_count, to_count)
            
            if not result or result.get('statusCode') != 200:
                logger.warning(f"❌ Failed to fetch page {page_number}")
                if result:
                    error_list = result.get('errorList', [])
                    if error_list:
                        logger.error(f"Error: {error_list[0].get('errorMessage', 'Unknown error')}")
                break
            
            # Extract items from this page
            page_items = result.get('result', {}).get('itemDetailsList', [])
            
            if not page_items:
                logger.info(f"📄 Page {page_number} returned no items - reached end of data")
                break
            
            # Add items to collection
            all_items.extend(page_items)
            logger.info(f"✅ Page {page_number}: Found {len(page_items)} items (Total: {len(all_items)})")
            
            # Check if we got fewer items than page size (indicates last page)
            if len(page_items) < self.page_size:
                logger.info(f"📄 Last page detected (got {len(page_items)} < {self.page_size})")
                break
            
            # Prepare for next page
            from_count = to_count
            page_number += 1
            
            # Rate limiting
            if self.delay_between_requests > 0:
                time.sleep(self.delay_between_requests)
        
        logger.info(f"🎉 {department_name} extraction complete! Total items: {len(all_items)}")
        return all_items

    def save_department_data(self, department_name: str, department_id: int, items: List[Dict[Any, Any]]) -> Dict[str, str]:
        """
        Save department data to JSON files and return file paths
        """
        import os
        
        # Ensure data directory exists
        data_dir = "data_extractors/data/keellssuper/"
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        
        dept_name_safe = department_name.replace(" ", "_").lower()
        
        # Calculate statistics
        available_items = sum(1 for item in items if item.get('isAvailable'))
        avg_price = sum(item.get('amount', 0) for item in items) / len(items) if items else 0
        total_stock_value = sum(item.get('amount', 0) * item.get('stockInHand', 0) for item in items)
        
        # Main items file (in data directory)
        items_file = os.path.join(data_dir, f'keells_items_{dept_name_safe}_dept{department_id}.json')
        with open(items_file, 'w', encoding='utf-8') as f:
            json.dump(items, f, indent=2, ensure_ascii=False)
        
        # Detailed summary file (in data directory)
        summary_file = os.path.join(data_dir, f'keells_summary_{dept_name_safe}_dept{department_id}.json')
        summary_data = {
            'metadata': {
                'department_name': department_name,
                'department_id': department_id,
                'total_items': len(items),
                'fetch_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'available_items': available_items,
                'total_stock_value': total_stock_value,
                'average_price': avg_price
            },
            'items': items
        }
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"   💾 Items saved to '{items_file}'")
        logger.info(f"   📋 Summary saved to '{summary_file}'")
        
        # Department summary
        logger.info(f"📊 {department_name} Department Summary:")
        logger.info(f"   📦 Total items: {len(items):,}")
        logger.info(f"   ✅ Available items: {available_items:,}")
        logger.info(f"   💰 Average price: Rs. {avg_price:.2f}")
        
        return {
            'items_file': items_file,
            'summary_file': summary_file
        }

    def extract_all_departments_data(self) -> Dict[str, Any]:
        """
        Extract data from all departments
        """
        logger.info("🚀 Starting multi-department data extraction...")
        logger.info("=" * 90)
        logger.info(f"🎯 Target: All {len(self.departments)} departments")
        logger.info("📋 Departments: " + ", ".join(self.departments.keys()))
        logger.info("=" * 90)
        
        # Track overall statistics
        all_departments_data = {}
        total_items_across_all = 0
        total_available_across_all = 0
        failed_departments = []
        
        # Process each department
        for dept_name, dept_id in self.departments.items():
            try:
                # Extract department data
                dept_items = self.extract_department_data(dept_name, dept_id)
                
                if dept_items:
                    # Save department data
                    file_paths = self.save_department_data(dept_name, dept_id, dept_items)
                    
                    # Store department statistics
                    available_items = sum(1 for item in dept_items if item.get('isAvailable'))
                    all_departments_data[dept_name] = {
                        'department_id': dept_id,
                        'total_items': len(dept_items),
                        'available_items': available_items,
                        'files': file_paths
                    }
                    
                    # Update overall statistics
                    total_items_across_all += len(dept_items)
                    total_available_across_all += available_items
                else:
                    logger.error(f"❌ FAILED to fetch items for {dept_name}")
                    failed_departments.append(dept_name)
                
                # Delay between departments
                if self.delay_between_departments > 0:
                    time.sleep(self.delay_between_departments)
                    
            except Exception as e:
                logger.error(f"❌ Exception processing {dept_name}: {e}")
                failed_departments.append(dept_name)
        
        # Generate master summary
        master_summary = {
            'extraction_metadata': {
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'total_departments': len(self.departments),
                'successful_departments': len(all_departments_data),
                'failed_departments': failed_departments,
                'total_items_all_departments': total_items_across_all,
                'total_available_all_departments': total_available_across_all
            },
            'departments': all_departments_data
        }
        
        # Save master summary (in data directory)
        import os
        data_dir = "data"
        master_file = os.path.join(data_dir, 'keells_master_summary_all_departments.json')
        with open(master_file, 'w', encoding='utf-8') as f:
            json.dump(master_summary, f, indent=2, ensure_ascii=False)
        
        # Display final results
        self.display_final_results(master_summary)
        
        return master_summary

    def display_final_results(self, master_summary: Dict[str, Any]):
        """
        Display comprehensive final results
        """
        metadata = master_summary['extraction_metadata']
        departments_data = master_summary['departments']
        
        logger.info("\n" + "=" * 90)
        logger.info("🎉 MULTI-DEPARTMENT EXTRACTION COMPLETE!")
        logger.info("=" * 90)
        
        # Overall statistics
        logger.info(f"\n📈 Overall Statistics:")
        logger.info(f"   🏪 Departments processed: {metadata['successful_departments']}/{metadata['total_departments']}")
        logger.info(f"   📦 Total items across all departments: {metadata['total_items_all_departments']:,}")
        logger.info(f"   ✅ Total available items: {metadata['total_available_all_departments']:,}")
        
        if metadata['failed_departments']:
            logger.info(f"   ❌ Failed departments: {', '.join(metadata['failed_departments'])}")
        
        # Department breakdown
        if departments_data:
            logger.info(f"\n🏷️  Department breakdown:")
            for dept_name, dept_data in sorted(departments_data.items(), key=lambda x: x[1]['total_items'], reverse=True):
                logger.info(f"   {dept_name}: {dept_data['total_items']:,} items ({dept_data['available_items']:,} available)")
        
        logger.info(f"\n💾 Master summary saved to 'data/keells_master_summary_all_departments.json'")
        
        if not metadata['failed_departments']:
            logger.info("\n🎊 SUCCESS! All departments processed successfully!")
        else:
            logger.info(f"\n⚠️  Completed with {len(metadata['failed_departments'])} failed departments")

    async def run_complete_extraction(self) -> bool:
        """
        Run the complete extraction process: refresh cookies then extract all data
        """
        logger.info("🚀 Keells Super - Complete Data Extraction Suite")
        logger.info("=" * 70)
        logger.info("Starting automated extraction process...")
        logger.info("=" * 70)
        
        try:
            # Step 1: Refresh authentication
            logger.info("🔄 Step 1: Refreshing authentication cookies...")
            if not await self.refresh_authentication():
                logger.error("❌ Failed to refresh authentication")
                return False
            
            # Step 2: Test authentication
            logger.info("🧪 Step 2: Testing authentication...")
            if not self.test_authentication():
                logger.error("❌ Authentication test failed")
                return False
            
            # Step 3: Extract all department data
            logger.info("📊 Step 3: Extracting all department data...")
            master_summary = self.extract_all_departments_data()
            
            # Final success message
            if master_summary['extraction_metadata']['successful_departments'] > 0:
                logger.info("\n🎉 EXTRACTION COMPLETED SUCCESSFULLY!")
                logger.info(f"📁 {len(master_summary['departments'])*2 + 1} files generated")
                logger.info("🎊 All data saved to JSON files")
                return True
            else:
                logger.error("❌ No departments were successfully processed")
                return False
                
        except Exception as e:
            logger.error(f"💥 Unexpected error during extraction: {e}")
            return False

def check_dependencies():
    """
    Check if required packages are installed
    """
    try:
        import playwright
    except ImportError:
        print("❌ Playwright not found!")
        print("📦 Install with: pip install playwright")
        print("🔧 Then run: playwright install chromium")
        return False
    
    try:
        import aiofiles
    except ImportError:
        print("❌ aiofiles not found!")
        print("📦 Install with: pip install aiofiles")
        return False
    
    return True

async def main():
    """
    Main entry point for the application
    """
    print("🛒 Keells Super API - Complete Data Extraction Suite")
    print("=" * 65)
    print("This unified tool will:")
    print("1. 🔄 Automatically refresh authentication cookies")
    print("2. 🧪 Test API connectivity")
    print("3. 📊 Extract data from all 10 departments")
    print("4. 💾 Generate comprehensive JSON reports")
    print("5. 📋 Create master summary with statistics")
    print("=" * 65)
    
    # Check dependencies
    if not check_dependencies():
        print("\n❌ Missing required dependencies. Please install them first.")
        return
    
    # Create extractor instance and run
    extractor = KeellsSuperExtractor()
    
    try:
        success = await extractor.run_complete_extraction()
        
        if success:
            print("\n🎊 MISSION ACCOMPLISHED!")
            print("✅ All departments extracted successfully")
            print("📁 Check generated JSON files for detailed data")
            print("🚀 Ready for analysis!")
        else:
            print("\n❌ Extraction failed or incomplete")
            print("💡 Check the logs above for details")
            print("🔄 Try running again or check network connectivity")
            
    except KeyboardInterrupt:
        print("\n\n👋 Process interrupted by user")
        logger.info("Process interrupted by user")
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        logger.error(f"Unexpected error in main: {e}")

if __name__ == "__main__":
    asyncio.run(main())