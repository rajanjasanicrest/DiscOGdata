import scrapy
import json
import random
import re
from urllib.parse import urlencode
from discogs_project.items import HDCDReleaseItem
from scrapy.utils.response import response_status_message


class CartridgeReleasesSpider(scrapy.Spider):
    name = 'cartridge_releases'
    allowed_domains = ['api.discogs.com', 'www.discogs.com', 'discogs.com']
    
    # Array of API tokens - add more tokens here
    tokens = [
        'zZaFIHWHmXNhFbFXzIsuAwGMntcsIfmLOoTzaMTM',
        'XSciRovaefoXkSYWYacJPLdFBeHTMmFjEqWglzfW',
        'ehyUVQwoDccixQvjndZJtLObcrIPFFrGtmlHoPDD',
        'tftkOeWVMLLGeZjjNuYakywofCbqPhofSknKjyiw',
        'SwGOEacOJRBbRnIsiiaaKIuyuKMSrHAAuFeCrReg',
        'OkNqNIphTzSgnQPDEpWUGrxrNjrJatXviqWPvxJQ',
        'dUDCFIDjXmIXrXPZjFOkwLntIqNweYaHJjgIakmv',
        'QVnIdFnauuhvFhLhQcHNwSLXBBrXqEeDSutsLPGk',
        'evgflzFHygHckPLMluhhQoagteyxaAuweAENUwDl',
        'YsOoNdxWgYaNIAWfcNPuGPkccKFHRdqBLgLlrTpx',
        'ApqQcGKmmTMAZywaRpIWEYlNqMjCsoYfwVXmuiEa',
        'xvWqYzwZBgoexfBXhZgXVUNmQwJWNKQgVTrmmmbL',
        'vYsQfvxZSxkXWCOmWNrHseBeGZHZrKIVGXaIzXjc',
        'gKWmNcrEMcuknGVnDWlaCtsHhTferRCSucFQQwec',
        'pkIdJAKWaBMSLPGYKrHfFlozePcIwpjtFiquuSIe',
        'nGyNehcUtPgXnzdxABhCbXoUnMRWuHTDlNWPzmxG',
        'erottgbxbtJlpggMdYtKETCsZkiMSegzrskHWuOw',
        'nSdcExkobAgDqQJoZgFfbEQvVNNMNFgrgAauXCgN',
        'VcyFHFzSCmRpDicGZMDjBXedjrSetLWSvCgytDBc',
        'rtxvJpTVOLeyzlVxKlqJWmCkISvKIIRESmYSVbGl',
        'vQdzUqRrUsOmHDZaYhmrLSXCtfmsCQpQFwzfuLYE',
        'LrDmPwiAPPMAmiqrvQjFxaFCfLKcuCUXiErDUSPr',
        'PJaTMVukadAGzEEhhuMrlUpjMRXmZeraPxpHUJeP',
        'vNWGEnmqRuYHjpZHCfQFIGXIAUswYRZWyFulTSQB',
        'nftOCCGVPNRWhdUBCuOWByfNGOlXcXuDxWnCqeEZ',
        'UhLtTSfVgtPoxHAFNcvMVOAIczVtrgAEUyvTUTQu',
        'EKHZPVgJPrrkHTCsIWtuaMWbWdDmudaEjKzxRllP',
        'tpcHJGazVEkAtOklxFSFDIseQkqzcWEmlWoeRHYf',
        # Add more tokens here as needed
    ]
    
    def __init__(self, input_file=None, tokens=None, output_file=None, *args, **kwargs):
        super(CartridgeReleasesSpider, self).__init__(*args, **kwargs)
        
        # Allow overriding tokens via command line (comma-separated)
        if tokens:
            self.tokens = [t.strip() for t in tokens.split(',')]
        
        # Ensure we have at least one token
        if not self.tokens:
            raise ValueError("At least one token must be provided")
        
        # Input file with release URLs (JSON format)
        self.input_file = input_file or 'lists/8-track cartridge.json'
        # Output file where scraped data is stored (JSONL format)
        self.output_file = output_file or 'data/Cartridge.jsonl'
        self.release_urls = []
        self.scraped_urls = set()  # Set to store already scraped URLs
    
    def get_random_token(self):
        """Get a random token from the tokens array"""
        return random.choice(self.tokens)
    
    def extract_release_id(self, url):
        """Extract release ID from URL"""
        # URL format: https://api.discogs.com/releases/249504
        match = re.search(r'/releases/(\d+)', url)
        if match:
            return match.group(1)
        else:
            match = re.search(r'/masters/(\d+)', url)
            if match:
                return match.group(1)
        return None
    
    def load_scraped_urls(self):
        """Load already scraped release URLs from output file (supports both JSON and JSONL formats)"""
        try:
            import os
            if os.path.exists(self.output_file):
                # Check if file is JSONL format (by extension or by trying to read line-by-line)
                is_jsonl = self.output_file.endswith('.jsonl')
                
                if is_jsonl:
                    # Read JSONL format (one JSON object per line)
                    with open(self.output_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            line = line.strip()
                            if not line:  # Skip empty lines
                                continue
                            try:
                                item = json.loads(line)
                                release_url = item.get('release_url', '')
                                release_code = item.get('release_code', '')
                                if release_url and release_code:
                                    self.scraped_urls.add(release_code)
                            except json.JSONDecodeError:
                                continue
                else:
                    # Read traditional JSON format (for backward compatibility)
                    with open(self.output_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        
                    # Handle both list and single dict formats
                    if isinstance(data, list):
                        for item in data:
                            release_url = item.get('release_url', '')
                            if release_url:
                                self.scraped_urls.add(release_url)
                    elif isinstance(data, dict):
                        release_url = data.get('release_url', '')
                        if release_url:
                            self.scraped_urls.add(release_url)
                
                self.logger.info(f'Loaded {len(self.scraped_urls)} already scraped URLs from {self.output_file}')
            else:
                self.logger.info(f'Output file {self.output_file} does not exist, starting fresh')
        except json.JSONDecodeError as e:
            self.logger.warning(f'Failed to parse output file (may be empty or corrupted): {e}')
        except Exception as e:
            self.logger.warning(f'Error reading output file: {e}')
    
    def start_requests(self):
        """Load release URLs from file and start requests"""
        # First, load already scraped URLs
        self.load_scraped_urls()
        
        try:
            with open(self.input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # Handle both list and single dict formats
            input_urls = []
            if isinstance(data, list):
                for item in data:
                    release_code = item.get('release_id')

                    release_url = item.get('release_url') or item.get('resource_url', '')
                    if release_url:
                        input_urls.append((release_url, release_code))
            elif isinstance(data, dict):
                release_code = data.get('release_id')
                release_url = data.get('release_url') or data.get('resource_url', '')
                if release_url:
                    input_urls.append((release_url, release_code))
            
            # Filter out already scraped URLs
            new_urls = [url[0] for url in input_urls if str(url[1]) not in self.scraped_urls]
            skipped_count = len(input_urls) - len(new_urls)
            
            self.logger.info(f'Loaded {len(input_urls)} release URLs from {self.input_file}')
            self.logger.info(f'Skipping {skipped_count} already scraped URLs')
            self.logger.info(f'Will scrape {len(new_urls)} new URLs')
            
            self.release_urls = new_urls
            
            # Start fetching release details
            for release_url in self.release_urls:
                release_id = self.extract_release_id(release_url)
                if release_id:
                    token = self.get_random_token()
                    api_url = f'https://api.discogs.com/releases/{release_id}?token={token}'
                    yield scrapy.Request(
                        url=api_url,
                        callback=self.parse_release,
                        meta={'release_url': release_url, 'release_id': release_id},
                        headers={'Accept': 'application/json'} , # API requests need JSON
                        dont_filter=True
                    )
                else:
                    self.logger.warning(f'Could not extract release ID from URL: {release_url}')
        except FileNotFoundError:
            self.logger.error(f'Input file not found: {self.input_file}')
        except json.JSONDecodeError as e:
            self.logger.error(f'Failed to parse JSON file: {e}')
        except Exception as e:
            self.logger.error(f'Error loading input file: {e}')
    
    def parse_release(self, response):
        """Parse release details and fetch artist information"""
        release_id = response.meta.get('release_id')
        release_url_from_meta = response.meta.get('release_url')

        if response.status == 404:
            self.logger.warning(f'Release {release_id} returned 404. Yielding fallback item.')
            item = HDCDReleaseItem()
            item['release_url'] = release_url_from_meta or response.url
            item['release_code'] = str(release_id) if release_id else ''
            yield item
            return

        try:
            release_data = json.loads(response.text)
            
            item = HDCDReleaseItem()
            
            # Extract release fields - use uri from response for release_url
            item['release_url'] = release_data.get('uri', '')  # Use uri instead of resource_url
            item['release'] = release_data.get('title', '')
            item['release_code'] = str(release_data.get('id', release_id))
            item['release_date'] = release_data.get('released', '')
            item['genre'] = release_data.get('genres', [])
            item['style'] = release_data.get('styles', [])
            item['format'] = release_data.get('formats', [])
            item['country'] = release_data.get('country', '')
            item['tracklist'] = release_data.get('tracklist', [])
            item['available_copies'] = release_data.get('num_for_sale', 0)
            item['available_low_price'] = release_data.get('lowest_price', 0)
            item['credits'] = release_data.get('extraartists', [])
            item['identifiers'] = release_data.get('identifiers', [])
            item['companies'] = release_data.get('companies', [])
            item['notes'] = release_data.get('notes', '')
            
            # Extract community stats
            community = release_data.get('community', {})
            item['have'] = community.get('have', 0)
            item['want'] = community.get('want', 0)
            rating = community.get('rating', {})
            item['average_rating'] = rating.get('average', 0)
            
            # Extract label information
            labels = release_data.get('labels', [])
            item['label'] = labels
            
            # Extract image URLs for pipeline
            images = release_data.get('images', [])
            item['image_urls'] = [img.get('uri') or img.get('resource_url', '') for img in images if img.get('uri') or img.get('resource_url')]
            
            # Extract artist information
            artists = release_data.get('artists', [])
            if artists:
                # Get primary artist (first one)
                primary_artist = artists[0]
                artist_id = primary_artist.get('id')
                artist_name = primary_artist.get('name', '')
                
                item['artist'] = artist_name
                item['artist_code'] = str(artist_id) if artist_id else ''
                
                # Fetch HTML page for price stats (low, high, median) using Zyte proxy
                uri = release_data.get('uri', '')
                if uri:
                    yield scrapy.Request(
                        url=uri,
                        callback=self.parse_price_stats,
                        meta={
                            'item': item,
                            'artist_id': artist_id,
                            'zyte': True,  # Use Zyte proxy for HTML requests
                            'dont_retry': False,  # Allow retries
                            'retry_times': 0,  # Track retry count
                        },
                        errback=self.errback_price_stats,
                        dont_filter=True
                    )
                elif artist_id:
                    # No URI, but we have artist ID - fetch artist details
                    token = self.get_random_token()
                    artist_url = f'https://api.discogs.com/artists/{artist_id}?token={token}'
                    yield scrapy.Request(
                        url=artist_url,
                        callback=self.parse_artist,
                        errback=self.errback_artist,
                        meta={'item': item},
                        headers={'Accept': 'application/json'},  # API requests need JSON
                        dont_filter=True
                    )
                else:
                    # No URI and no artist ID
                    yield item
            else:
                # No artists found, but still try to get price stats if we have URI
                uri = release_data.get('uri', '')
                if uri:
                    yield scrapy.Request(
                        url=uri,
                        callback=self.parse_price_stats,
                        meta={
                            'item': item,
                            'artist_id': None,
                            'zyte': True,
                            'dont_retry': False,
                            'retry_times': 0,
                        },
                        errback=self.errback_price_stats,
                        dont_filter=True
                    )
                else:
                    yield item
                
        except json.JSONDecodeError as e:
            self.logger.error(f'Failed to parse release JSON: {e}')
            self.logger.error(f'Response text: {response.text[:500]}')
        except Exception as e:
            self.logger.error(f'Error parsing release: {e}')
    
    def parse_price_stats(self, response):
        """Parse HTML page to extract price statistics (low, high, median)"""
        item = response.meta.get('item')
        artist_id = response.meta.get('artist_id')
        retry_times = response.meta.get('retry_times', 0)
        
        if not item:
            self.logger.error('No item found in meta for price stats response')
            return
        
        try:
            # Extract price stats from HTML
            # Looking for: <li><span class="name_qjn4_">Low:</span><span>--</span></li>
            low = None
            high = None
            median = None
            
            # Try to find the price stats section
            # The class name might vary, so we'll search for the text patterns
            low_match = response.xpath('//li[contains(., "Low:")]//span[2]/text()').get()
            high_match = response.xpath('//li[contains(., "High:")]//span[2]/text()').get()
            median_match = response.xpath('//li[contains(., "Median:")]//span[2]/text()').get()
            
            # Alternative XPath if the structure is different
            if not low_match:
                low_match = response.xpath('//li[.//span[contains(text(), "Low:")]]//span[last()]/text()').get()
            if not high_match:
                high_match = response.xpath('//li[.//span[contains(text(), "High:")]]//span[last()]/text()').get()
            if not median_match:
                median_match = response.xpath('//li[.//span[contains(text(), "Median:")]]//span[last()]/text()').get()
            
            # Clean and convert values
            if low_match:
                low_str = low_match.strip()
                if low_str and low_str != '--':
                    try:
                        low = float(low_str.replace('$', '').replace(',', '').strip())
                    except (ValueError, AttributeError):
                        low = low_str
            
            if high_match:
                high_str = high_match.strip()
                if high_str and high_str != '--':
                    try:
                        high = float(high_str.replace('$', '').replace(',', '').strip())
                    except (ValueError, AttributeError):
                        high = high_str
            
            if median_match:
                median_str = median_match.strip()
                if median_str and median_str != '--':
                    try:
                        median = float(median_str.replace('$', '').replace(',', '').strip())
                    except (ValueError, AttributeError):
                        median = median_str
            
            item['low'] = low
            item['high'] = high
            item['median'] = median
            
            self.logger.debug(f'Price stats for {item.get("release_code")}: Low={low}, High={high}, Median={median}')
            
            # Now fetch artist details if we have an artist ID
            if artist_id:
                token = self.get_random_token()
                artist_url = f'https://api.discogs.com/artists/{artist_id}?token={token}'
                yield scrapy.Request(
                    url=artist_url,
                    callback=self.parse_artist,
                    errback=self.errback_artist,
                    meta={'item': item},
                    headers={'Accept': 'application/json'},  # API requests need JSON
                    dont_filter=True
                )
            else:
                yield item
                
        except Exception as e:
            self.logger.error(f'Error parsing price stats: {e}')
            # Even if parsing fails, continue with artist fetch or yield item
            if artist_id:
                token = self.get_random_token()
                artist_url = f'https://api.discogs.com/artists/{artist_id}?token={token}'
                yield scrapy.Request(
                    url=artist_url,
                    callback=self.parse_artist,
                    errback=self.errback_artist,
                    meta={'item': item},
                    headers={'Accept': 'application/json'},  # API requests need JSON
                    dont_filter=True
                )
            else:
                yield item
    
    def errback_price_stats(self, failure):
        """Handle errors when fetching price stats page"""
        request = failure.request
        item = request.meta.get('item')
        artist_id = request.meta.get('artist_id')
        retry_times = request.meta.get('retry_times', 0)
        
        if not item:
            self.logger.error('No item found in meta for price stats error')
            return
        
        # Check if we should retry
        max_retries = 10
        if retry_times < max_retries:
            retry_times += 1
            self.logger.warning(f'Retrying price stats fetch (attempt {retry_times}/{max_retries}) for {request.url}')
            
            # Retry the request
            yield scrapy.Request(
                url=request.url,
                callback=self.parse_price_stats,
                meta={
                    'item': item,
                    'artist_id': artist_id,
                    'zyte': True,
                    'dont_retry': False,
                    'retry_times': retry_times,
                },
                errback=self.errback_price_stats,
                dont_filter=True
            )
        else:
            self.logger.error(f'Max retries reached for price stats: {request.url}')
            # Set default values and continue
            item['low'] = None
            item['high'] = None
            item['median'] = None
            
            # Continue with artist fetch or yield item
            if artist_id:
                token = self.get_random_token()
                artist_url = f'https://api.discogs.com/artists/{artist_id}?token={token}'
                yield scrapy.Request(
                    url=artist_url,
                    callback=self.parse_artist,
                    errback=self.errback_artist,
                    meta={'item': item},
                    headers={'Accept': 'application/json'},  # API requests need JSON
                    dont_filter=True
                )
            else:
                yield item
    
    def parse_artist(self, response):
        """Parse artist details and complete the item"""
        item = response.meta.get('item')
        
        if not item:
            self.logger.error('No item found in meta for artist response')
            return
        
        # Check if response is successful
        if response.status != 200:
            self.logger.warning(f'Artist request returned status {response.status} for {response.url}')
            # Set default values and yield item
            item['artist_profile'] = ''
            item['band_members'] = []
            item['artist_images_urls'] = []
            yield item
            return
        
        try:
            artist_data = json.loads(response.text)
            
            # Extract artist fields
            item['artist_profile'] = artist_data.get('profile', '')
            item['band_members'] = artist_data.get('groups', [])
            
            # Extract artist image URLs for pipeline
            artist_images = artist_data.get('images', [])
            item['artist_images_urls'] = [img.get('uri') or img.get('resource_url', '') for img in artist_images if img.get('uri') or img.get('resource_url')]
            
            yield item
            
        except json.JSONDecodeError as e:
            self.logger.error(f'Failed to parse artist JSON: {e}')
            self.logger.error(f'Response text: {response.text[:500]}')
            # Set default values and yield item even if artist parsing fails
            item['artist_profile'] = ''
            item['band_members'] = []
            item['artist_images_urls'] = []
            yield item
        except Exception as e:
            self.logger.error(f'Error parsing artist: {e}')
            # Set default values and yield item even if artist parsing fails
            item['artist_profile'] = ''
            item['band_members'] = []
            item['artist_images_urls'] = []
            yield item
    
    def errback_artist(self, failure):
        """Handle errors when fetching artist details (404, network errors, etc.)"""
        request = failure.request
        item = request.meta.get('item')
        
        if not item:
            self.logger.error('No item found in meta for artist error')
            return
        
        # Log the error
        if failure.value:
            self.logger.warning(f'Artist request failed for {request.url}: {failure.value}')
        else:
            self.logger.warning(f'Artist request failed for {request.url}: {failure}')
        
        # Set default values for artist fields and yield item
        # This ensures the item is not dropped even if artist fetch fails
        item['artist_profile'] = ''
        item['band_members'] = []
        item['artist_images_urls'] = []
        
        self.logger.info(f'Yielding item {item.get("release_code")} without artist data due to fetch failure')
        yield item

