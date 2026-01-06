import json
import os
import random

import scrapy
from urllib.parse import urlencode

from discogs_project.items import DiscogsItem


class DiscogsSpider(scrapy.Spider):
    name = 'discogs'
    allowed_domains = ['api.discogs.com']
    base_url = 'https://api.discogs.com/database/search'
    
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
        # Add more tokens here as needed
    ]
    
    # Default parameters from the curl command (without token)
    default_params = {
        'format': 'Vinyl',
        'country': 'US',
        'per_page': '100',
        'type': 'release'
    }
    
    genres = [
        'Rock',
        'Hip Hop',
        'Electronic',
        'Pop',
        'Funk / Soul',
        'Folk, World, & Country',
        'Non-Music',
        'Stage & Screen',
        'Jazz',
        'Blues',
        'Reggae',
        'Classical',
        'Latin',
        "Children's",
        'Brass & Military',
    ]
    
    def __init__(
        self,
        format=None,
        country=None,
        per_page=None,
        tokens=None,
        list_file='vinyl.json',
        state_file=None,
        resume_from_state=True,
        year=None,
        *args,
        **kwargs,
    ):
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
        
        # Prepare list/state file paths for deduplication & resume support
        format_key = self.params.get('format').lower()
        self.list_file = list_file or os.path.join('lists', f'{format_key}.json')
        self.state_file = state_file or os.path.join('lists', f'{format_key}_state.json')
        self.resume_from_state = self._to_bool(resume_from_state)
        self.existing_ids = set()
        self.start_page = 1
        self.current_genre_index = 0
        self.year = year
        # Track 404 URLs for logging
        self.not_found_urls = []
        self.not_found_file = os.path.join('lists', f'{format_key}_404.json')
        
        self._load_existing_items()
        self._load_progress()

    def _to_bool(self, value):
        if isinstance(value, bool):
            return value
        if value is None:
            return True
        return str(value).strip().lower() in ('1', 'true', 'yes', 'y', 'on')

    def _load_existing_items(self):
        """Load existing release IDs from pre-built list files to avoid duplicates."""
        if not self.list_file or not os.path.exists(self.list_file):
            self.logger.info(f'No existing list file found at {self.list_file}, starting fresh')
            return
        
        try:
            with open(self.list_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if isinstance(data, list):
                for item in data:
                    release_id = item.get('release_id')
                    if release_id is not None:
                        self.existing_ids.add(str(release_id))
            elif isinstance(data, dict):
                release_id = data.get('release_id')
                if release_id is not None:
                    self.existing_ids.add(str(release_id))
            
            self.logger.info(f'Loaded {len(self.existing_ids)} existing release ids from {self.list_file}')
        except json.JSONDecodeError as exc:
            self.logger.warning(f'Could not parse list file {self.list_file}: {exc}')
        except Exception as exc:
            self.logger.warning(f'Failed to read list file {self.list_file}: {exc}')

    def _load_progress(self):
        """Read pending page number (and genre index) from a state file if resume is enabled."""
        if not self.resume_from_state or not self.state_file:
            return
        
        if not os.path.exists(self.state_file):
            return
        
        try:
            with open(self.state_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            next_page = int(data.get('next_page', 1))
            genre_index = data.get('genre_index', 0)
            self.start_page = max(1, next_page)
            if isinstance(genre_index, int) and 0 <= genre_index < len(self.genres):
                self.current_genre_index = genre_index
            else:
                self.logger.warning(
                    f'Invalid genre index {genre_index} found in {self.state_file}, defaulting to 0'
                )
                self.current_genre_index = 0
            self.logger.info(
                f'Resuming scrape for genre index {self.current_genre_index} from page {self.start_page}'
            )
        except Exception as exc:
            self.logger.warning(f'Failed to load state file {self.state_file}: {exc}')

    def _save_progress(self, genre_index, next_page):
        """Persist the next page number so the spider can resume later."""
        if not self.resume_from_state or not next_page or not self.state_file:
            return
        
        try:
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            with open(self.state_file, 'w', encoding='utf-8') as f:
                data = {'next_page': next_page}
                if genre_index is not None:
                    data['genre_index'] = genre_index
                json.dump(data, f)
        except Exception as exc:
            self.logger.warning(f'Failed to save progress to {self.state_file}: {exc}')

    def _clear_progress(self):
        """Remove progress file when scraping completes."""
        if not self.state_file or not os.path.exists(self.state_file):
            return
        try:
            os.remove(self.state_file)
        except OSError as exc:
            self.logger.warning(f'Failed to remove state file {self.state_file}: {exc}')
    
    def get_random_token(self):
        """Get a random token from the tokens array"""
        return random.choice(self.tokens)
    
    def start_requests(self):
        """Generate the initial request to the Discogs API"""
        
        if not self.genres:
            self.logger.info('No genres configured, running without genre filter')
            request = self._build_request(None, self.start_page, self.year)
            if request:
                self.logger.info(f'Starting scrape with URL: {request.url}')
                self.logger.info(f'Using token pool of {len(self.tokens)} tokens')
                yield request
            return
        
        if self.current_genre_index >= len(self.genres):
            self.logger.info('All genres already processed according to state file')
            self._clear_progress()
            return
        
        request = self._build_request(self.current_genre_index, self.start_page, self.year)
        if request:
            self.logger.info(f'Starting scrape with URL: {request.url}')
            self.logger.info(f'Using token pool of {len(self.tokens)} tokens')
            yield request
    
    def parse(self, response):
        """Parse the JSON response from Discogs API"""
        # Check for 404 status code
        if response.status == 404:
            url = response.url
            self.logger.warning(f'404 Not Found: {url}')
            error_entry = {
                'url': url,
                'status': 404,
                'genre': response.meta.get('genre'),
                'page': response.meta.get('page'),
                'timestamp': None
            }
            if error_entry not in self.not_found_urls:
                self.not_found_urls.append(error_entry)
            return
        
        try:
            data = json.loads(response.text)
            
            # Extract pagination info
            pagination = data.get('pagination', {})
            current_page = response.meta.get('page', 1)
            genre_index = response.meta.get('genre_index')
            genre = response.meta.get('genre')
            per_page = pagination.get('per_page', 100)
            pages = pagination.get('pages', 1)
            
            if genre:
                self.logger.info(
                    f'Genre "{genre}": page {current_page} of {pages} - '
                    f'{len(data.get("results", []))} results'
                )
            else:
                self.logger.info(
                    f'Page {current_page} of {pages} - Found {len(data.get("results", []))} results'
                )
            
            # Extract release URLs from results
            results = data.get('results', [])
            new_items = 0
            skipped_items = 0
            for result in results:
                item = DiscogsItem()
                
                # Extract release URL (resource_url or uri)
                release_url = result.get('resource_url') or result.get('uri', '')
                release_id = result.get('id', '')
                release_id_str = str(release_id)
                
                if release_id_str and release_id_str in self.existing_ids:
                    skipped_items += 1
                    continue
                
                item['release_url'] = release_url
                item['release_id'] = release_id
                item['title'] = result.get('title', '')
                item['type'] = result.get('type', '')
                item['format'] = result.get('format', [])
                item['country'] = result.get('country', '')
                item['year'] = result.get('year', '')
                item['label'] = result.get('label', [])
                item['catalog_number'] = result.get('catno', '')
                
                if release_id_str:
                    self.existing_ids.add(release_id_str)
                new_items += 1
                yield item
            
            if skipped_items:
                self.logger.info(f'Skipped {skipped_items} duplicate items already present in {self.list_file}')
            if not new_items:
                self.logger.info('No new items found on this page')
            
            # Handle pagination - follow next page if available
            if current_page < pages:
                next_page = current_page + 1
                self.logger.info(
                    f'Following next page {next_page} for genre {genre if genre else "N/A"}'
                )
                self._save_progress(genre_index, next_page)
                request = self._build_request(genre_index, next_page, self.year)
                if request:
                    yield request
            else:
                if genre_index is not None and genre_index + 1 < len(self.genres):
                    next_genre_index = genre_index + 1
                    self.logger.info(
                        f'Completed genre "{genre}". Moving to next genre '
                        f'"{self.genres[next_genre_index]}"'
                    )
                    self._save_progress(next_genre_index, 1)
                    request = self._build_request(next_genre_index, 1, self.year)
                    if request:
                        yield request
                else:
                    self._clear_progress()
                
        except json.JSONDecodeError as e:
            self.logger.error(f'Failed to parse JSON response: {e}')
            self.logger.error(f'Response text: {response.text[:500]}')
        except Exception as e:
            self.logger.error(f'Error parsing response: {e}')

    def _build_request(self, genre_index, page, year=None):
        params = self.params.copy()
        genre_value = None
        if genre_index is not None and isinstance(genre_index, int):
            if 0 <= genre_index < len(self.genres):
                genre_value = self.genres[genre_index]
                params['genre'] = genre_value
            else:
                self.logger.warning(f'Genre index {genre_index} out of range')
                return None
        if year:
            params['year'] = str(year)
        params['token'] = self.get_random_token()
        params['page'] = str(page)
        url = f"{self.base_url}?{urlencode(params)}"
        meta = {'page': page, 'genre_index': genre_index}
        if genre_value:
            meta['genre'] = genre_value
        return scrapy.Request(
            url=url,
            callback=self.parse,
            errback=self.errback_http,
            meta=meta
        )
    
    def errback_http(self, failure):
        """Handle HTTP errors, specifically 404 responses"""
        request = failure.request
        url = request.url
        
        # Check if it's an HTTP error with 404 status
        response = None
        if hasattr(failure, 'value') and failure.value:
            if hasattr(failure.value, 'response'):
                response = failure.value.response
            elif hasattr(failure.value, 'status') and failure.value.status == 404:
                # Direct HTTPError with 404
                self.logger.warning(f'404 Not Found: {url}')
                error_entry = {
                    'url': url,
                    'status': 404,
                    'genre': request.meta.get('genre'),
                    'page': request.meta.get('page'),
                    'timestamp': None
                }
                if error_entry not in self.not_found_urls:
                    self.not_found_urls.append(error_entry)
                return
        
        # Check response status if available
        if response and response.status == 404:
            self.logger.warning(f'404 Not Found: {url}')
            error_entry = {
                'url': url,
                'status': 404,
                'genre': request.meta.get('genre'),
                'page': request.meta.get('page'),
                'timestamp': None
            }
            if error_entry not in self.not_found_urls:
                self.not_found_urls.append(error_entry)
            return
        
        # For other errors, log but don't track
        error_msg = str(failure.value) if failure.value else str(failure)
        self.logger.error(f'Request failed for {url}: {error_msg}')
    
    def closed(self, reason):
        """Called when the spider closes - save 404 URLs to JSON file"""
        if self.not_found_urls:
            try:
                os.makedirs(os.path.dirname(self.not_found_file), exist_ok=True)
                with open(self.not_found_file, 'w', encoding='utf-8') as f:
                    json.dump(self.not_found_urls, f, indent=2, ensure_ascii=False)
                self.logger.info(
                    f'Saved {len(self.not_found_urls)} 404 URLs to {self.not_found_file}'
                )
            except Exception as e:
                self.logger.error(f'Failed to save 404 URLs to {self.not_found_file}: {e}')
        else:
            self.logger.info('No 404 URLs to save')

