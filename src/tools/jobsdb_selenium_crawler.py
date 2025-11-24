"""
JobsDB Web Crawler using Selenium - For Hong Kong Job Market
Bypasses anti-bot protection to scrape job postings from JobsDB
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import yaml
import time
import os
from typing import List, Dict, Optional, Any
from langchain_core.tools import tool
from pathlib import Path
import logging
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JobsDBCrawler:
    """JobsDB Website Crawler using Selenium"""
    
    def __init__(self, config_path: str = "config.yaml", headless: bool = True):
        """
        Initialize the JobsDB crawler with Selenium
        
        Args:
            config_path: Path to configuration file
            headless: Whether to run browser in headless mode
        """
        self.config = self._load_config(config_path)
        self.headless = headless
        self.driver = None
        
        # Get JobsDB config
        self.jobsdb_config = self.config.get('job_websites', {}).get('JobSDB', {})
        if not self.jobsdb_config.get('enabled', False):
            logger.warning("JobsDB is disabled in config")
        
        self.base_url = self.jobsdb_config.get('base_url', 'https://hk.jobsdb.com/')
        self.max_jobs = self.config.get('crawler_settings', {}).get('max_jobs_per_site', 10)
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration file"""
        if not os.path.isabs(config_path):
            config_path = os.path.join(os.getcwd(), config_path)
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                logger.info(f"Successfully loaded config file: {config_path}")
                return config
        except Exception as e:
            logger.error(f"Failed to load config file: {e}")
            return {'job_websites': {}, 'crawler_settings': {}}
    
    def _setup_driver(self):
        """Setup Selenium WebDriver with anti-detection measures"""
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless')
            
            # Anti-detection measures
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Set a realistic user agent
            chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            # Window size
            chrome_options.add_argument('--window-size=1920,1080')
            
            self.driver = webdriver.Chrome(options=chrome_options)
            
            # Execute script to hide webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Selenium WebDriver initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup WebDriver: {e}")
            return False
    
    def _close_driver(self):
        """Close the WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("WebDriver closed")
            except Exception as e:
                logger.error(f"Error closing WebDriver: {e}")
    
    def _build_search_url(self, keywords: str, location: str = "") -> str:
        """
        Build JobsDB search URL based on keywords and location
        
        Args:
            keywords: Job search keywords
            location: Location (optional)
            
        Returns:
            Formatted search URL
        """
        # Convert keywords to URL-friendly format
        keyword_slug = keywords.lower().replace(' ', '-').replace('/', '-')
        
        if location:
            location_slug = location.lower().replace(' ', '-')
            url = f"{self.base_url}{keyword_slug}-jobs/in-{location_slug}"
        else:
            url = f"{self.base_url}{keyword_slug}-jobs"
        
        logger.info(f"Built search URL: {url}")
        return url
    
    def _extract_job_info(self, job_card) -> Optional[Dict[str, Any]]:
        """
        Extract job information from a job card element
        
        Args:
            job_card: Selenium WebElement representing a job card
            
        Returns:
            Dictionary with job information or None if extraction fails
        """
        try:
            job_info = {}
            
            # Extract job title - using exact selectors from the HTML
            try:
                title_elem = job_card.find_element(By.CSS_SELECTOR, 'a[data-automation="jobTitle"]')
                job_info['job_title'] = title_elem.text.strip()
            except NoSuchElementException:
                try:
                    # Fallback to h3 containing the title
                    title_elem = job_card.find_element(By.CSS_SELECTOR, 'h3')
                    job_info['job_title'] = title_elem.text.strip()
                except:
                    job_info['job_title'] = "Title not found"
            
            # Extract company name
            try:
                company_elem = job_card.find_element(By.CSS_SELECTOR, 'a[data-automation="jobCompany"]')
                job_info['company'] = company_elem.text.strip()
            except NoSuchElementException:
                try:
                    # Fallback
                    company_elem = job_card.find_element(By.CSS_SELECTOR, '[data-type="company"]')
                    job_info['company'] = company_elem.text.strip()
                except:
                    job_info['company'] = "Company not specified"
            
            # Extract location
            try:
                # JobsDB may have multiple location links, get all and join
                location_elems = job_card.find_elements(By.CSS_SELECTOR, '[data-automation="jobLocation"]')
                if location_elems:
                    locations = [elem.text.strip() for elem in location_elems if elem.text.strip()]
                    job_info['location'] = ", ".join(locations)
                else:
                    job_info['location'] = "Location not specified"
            except:
                job_info['location'] = "Location not specified"
            
            # Extract salary
            try:
                salary_elem = job_card.find_element(By.CSS_SELECTOR, '[data-automation="jobSalary"]')
                job_info['salary_range'] = salary_elem.text.strip()
            except NoSuchElementException:
                job_info['salary_range'] = "Negotiable"
            
            # Extract job URL
            try:
                link_elem = job_card.find_element(By.CSS_SELECTOR, 'a[data-automation="job-list-item-link-overlay"]')
                job_url = link_elem.get_attribute('href')
                # Make sure URL is absolute
                if job_url and not job_url.startswith('http'):
                    job_info['job_url'] = self.base_url.rstrip('/') + job_url
                else:
                    job_info['job_url'] = job_url
            except NoSuchElementException:
                job_info['job_url'] = self.base_url
            
            # Extract job description/snippet
            try:
                desc_elem = job_card.find_element(By.CSS_SELECTOR, '[data-automation="jobShortDescription"]')
                job_info['job_description'] = desc_elem.text.strip()[:200]
            except NoSuchElementException:
                job_info['job_description'] = "No description available"
            
            # Extract posted date
            try:
                date_elem = job_card.find_element(By.CSS_SELECTOR, '[data-automation="jobListingDate"]')
                job_info['posted_date'] = date_elem.text.strip()
            except NoSuchElementException:
                job_info['posted_date'] = "Date not specified"
            
            # Default values
            job_info['source_website'] = 'JobsDB'
            job_info['requirements'] = 'See job description'
            job_info['tech_stack'] = 'Not specified'
            
            return job_info
            
        except Exception as e:
            logger.warning(f"Failed to extract job info: {e}")
            return None
    
    def search_jobs(self, keywords: str, location: str = "", max_results: int = None) -> List[Dict[str, Any]]:
        """
        Search for jobs on JobsDB using Selenium
        
        Args:
            keywords: Search keywords (e.g., "Software Engineer", "Python Developer")
            location: Work location (e.g., "Hong Kong", "Central")
            max_results: Maximum number of results to return (default from config)
            
        Returns:
            List of job information dictionaries
        """
        if max_results is None:
            max_results = self.max_jobs
        
        jobs = []
        
        # Setup driver
        if not self._setup_driver():
            logger.error("Cannot proceed without WebDriver")
            return jobs
        
        try:
            # Build and navigate to search URL
            search_url = self._build_search_url(keywords, location)
            logger.info(f"Navigating to: {search_url}")
            self.driver.get(search_url)
            
            # Wait for page to load
            time.sleep(3)
            
            # Wait for job listings to appear
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, 'article[data-testid="job-card"]'))
                )
                logger.info("Job listings loaded")
            except TimeoutException:
                logger.warning("Timeout waiting for job listings to load")
                # Try to continue anyway
            
            # Find all job cards using the correct selector from HTML
            job_cards = []
            try:
                job_cards = self.driver.find_elements(By.CSS_SELECTOR, 'article[data-testid="job-card"]')
                logger.info(f"Found {len(job_cards)} job cards")
            except Exception as e:
                logger.error(f"Failed to find job cards: {e}")
                # Try fallback selectors
                fallback_selectors = [
                    'article[data-automation="normalJob"]',
                    'article',
                    '[data-search-sol-meta]'
                ]
                for selector in fallback_selectors:
                    try:
                        job_cards = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        if job_cards:
                            logger.info(f"Found {len(job_cards)} job cards using fallback selector: {selector}")
                            break
                    except:
                        continue
            
            if not job_cards:
                logger.warning("No job cards found on the page")
                return jobs
            
            # Extract information from each job card
            for idx, job_card in enumerate(job_cards[:max_results]):
                try:
                    # Scroll to element to ensure it's visible
                    self.driver.execute_script("arguments[0].scrollIntoView(true);", job_card)
                    time.sleep(0.5)
                    
                    job_info = self._extract_job_info(job_card)
                    if job_info and job_info['job_title'] != "Title not found":
                        jobs.append(job_info)
                        logger.info(f"Extracted job {len(jobs)}: {job_info['job_title']}")
                    
                except Exception as e:
                    logger.warning(f"Error processing job card {idx}: {e}")
                    continue
            
            logger.info(f"Successfully extracted {len(jobs)} jobs from JobsDB")
            
        except Exception as e:
            logger.error(f"Error during job search: {e}")
            
        finally:
            self._close_driver()
        
        return jobs


# Global crawler instance
_crawler_instance = None

def get_jobsdb_crawler() -> JobsDBCrawler:
    """Get JobsDB crawler singleton instance"""
    global _crawler_instance
    if _crawler_instance is None:
        _crawler_instance = JobsDBCrawler()
    return _crawler_instance


@tool
def search_jobsdb_tool(keywords: str, location: str = "") -> str:
    """
    Search for job postings from JobsDB using Selenium to bypass anti-bot protection.
    
    This tool uses Selenium WebDriver to scrape job information from JobsDB Hong Kong,
    bypassing anti-bot protections that block simple HTTP requests.
    Optimized for Hong Kong job market.
    
    Args:
        keywords: Search keywords, e.g., "Software Engineer", "Python Developer", "Data Analyst"
        location: Work location, e.g., "Hong Kong", "Central", "Kowloon", leave empty for all locations
    
    Returns:
        Formatted string containing all found job details from JobsDB
    
    Examples:
        >>> search_jobsdb_tool("Python Developer", "Hong Kong")
        >>> search_jobsdb_tool("Frontend Engineer", "Central")
        >>> search_jobsdb_tool("Data Scientist", "")
    """
    try:
        crawler = get_jobsdb_crawler()
        jobs = crawler.search_jobs(keywords, location)
        
        if not jobs:
            return f"No jobs found on JobsDB for keywords '{keywords}'. Suggestions:\n1. Try more general keywords\n2. Check if JobsDB website is accessible\n3. The website structure may have changed"
        
        # Format output
        result = f"Found {len(jobs)} jobs on JobsDB:\n\n"
        
        for idx, job in enumerate(jobs, 1):
            result += f"【Job {idx}】\n"
            result += f"Job Title: {job.get('job_title', 'Unknown')}\n"
            result += f"Company: {job.get('company', 'Not specified')}\n"
            result += f"Location: {job.get('location', 'Not specified')}\n"
            result += f"Salary: {job.get('salary_range', 'Negotiable')}\n"
            result += f"Posted: {job.get('posted_date', 'Date not specified')}\n"
            result += f"URL: {job.get('job_url', '#')}\n"
            result += f"Description: {job.get('job_description', 'No description available')}\n"
            result += f"Source: {job.get('source_website', 'JobsDB')}\n"
            result += "-" * 80 + "\n\n"
        
        return result
        
    except Exception as e:
        error_msg = f"Error occurred while searching JobsDB: {str(e)}"
        logger.error(error_msg)
        return error_msg


# Export tools
__all__ = ['JobsDBCrawler', 'search_jobsdb_tool', 'get_jobsdb_crawler']


if __name__ == "__main__":
    # Test code
    print("Testing JobsDB crawler with Selenium...")
    print("=" * 80)
    
    result = search_jobsdb_tool("Software Engineer", "Hong Kong")
    print(result)
