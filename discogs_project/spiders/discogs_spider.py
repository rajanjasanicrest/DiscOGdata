import scrapy
import json
import random
from urllib.parse import urlencode
from discogs_project.items import DiscogsItem


class DiscogsSpider(scrapy.Spider):
    name = 'discogs'
    allowed_domains = ['api.discogs.com']
    
    # Array of API tokens - add more tokens here
    tokens = [
        'zZaFIHWHmXNhFbFXzIsuAwGMntcsIfmLOoTzaMTM',
        'XSciRovaefoXkSYWYacJPLdFBeHTMmFjEqWglzfW',
        'ehyUVQwoDccixQvjndZJtLObcrIPFFrGtmlHoPDD',
        # Add more tokens here as needed
        # 'token2_here',
        # 'token3_here',
    ]
    
    # Default parameters from the curl command (without token)
    default_params = {
        'format': 'SACD',
        'country': 'US',
        'per_page': '100'
    }
    
    def __init__(self, format=None, country=None, per_page=None, tokens=None, *args, **kwargs):
        super(DiscogsSpider, self).__init__(*args, **kwargs)
        
        # Allow overriding tokens via command line (comma-separated)
        if tokens:
            self.tokens = [t.strip() for t in tokens.split(',')]
        
        # Ensure we have at least one token
        if not self.tokens:
            raise ValueError("At least one token must be provided")
        
        # Allow overriding parameters via command line
        self.params = self.default_params.copy()
        if format:
            self.params['format'] = format
        if country:
            self.params['country'] = country
        if per_page:
            self.params['per_page'] = per_page
    
    def get_random_token(self):
        """Get a random token from the tokens array"""
        return random.choice(self.tokens)
    
    def start_requests(self):
        """Generate the initial request to the Discogs API"""
        base_url = 'https://api.discogs.com/database/search'
        params = self.params.copy()
        params['token'] = self.get_random_token()
        url = f"{base_url}?{urlencode(params)}"
        
        self.logger.info(f'Starting scrape with URL: {url}')
        self.logger.info(f'Using token pool of {len(self.tokens)} tokens')
        yield scrapy.Request(url=url, callback=self.parse, meta={'page': 1})
    
    def parse(self, response):
        """Parse the JSON response from Discogs API"""
        try:
            data = json.loads(response.text)
            
            # Extract pagination info
            pagination = data.get('pagination', {})
            current_page = response.meta.get('page', 1)
            per_page = pagination.get('per_page', 100)
            pages = pagination.get('pages', 1)
            
            self.logger.info(f'Page {current_page} of {pages} - Found {len(data.get("results", []))} results')
            
            # Extract release URLs from results
            results = data.get('results', [])
            for result in results:
                item = DiscogsItem()
                
                # Extract release URL (resource_url or uri)
                release_url = result.get('resource_url') or result.get('uri', '')
                item['release_url'] = release_url
                item['release_id'] = result.get('id', '')
                item['title'] = result.get('title', '')
                item['type'] = result.get('type', '')
                item['format'] = result.get('format', [])
                item['country'] = result.get('country', '')
                item['year'] = result.get('year', '')
                item['label'] = result.get('label', [])
                item['catalog_number'] = result.get('catno', '')
                
                yield item
            
            # Handle pagination - follow next page if available
            if current_page < pages:
                next_page = current_page + 1
                base_url = 'https://api.discogs.com/database/search'
                next_params = self.params.copy()
                next_params['token'] = self.get_random_token()  # Use random token for each request
                next_params['page'] = str(next_page)
                next_url = f"{base_url}?{urlencode(next_params)}"
                
                self.logger.info(f'Following next page: {next_page}')
                yield scrapy.Request(
                    url=next_url,
                    callback=self.parse,
                    meta={'page': next_page}
                )
                
        except json.JSONDecodeError as e:
            self.logger.error(f'Failed to parse JSON response: {e}')
            self.logger.error(f'Response text: {response.text[:500]}')
        except Exception as e:
            self.logger.error(f'Error parsing response: {e}')

