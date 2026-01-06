import json
import os
import random

import scrapy
from urllib.parse import urlencode

from discogs_project.items import DiscogsItem


class DiscogsYearSpider(scrapy.Spider):
    name = 'discogs_year'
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
        year=None,
        years=None,
        tokens=None,
        list_file=None,
        state_file=None,
        resume_from_state=True,
        *args,
        **kwargs,
    ):
        super(DiscogsYearSpider, self).__init__(*args, **kwargs)
        
        # Allow overriding tokens via command line (comma-separated)
        if tokens:
            self.tokens = [t.strip() for t in tokens.split(',')]
        
        # Ensure we have at least one token
        if not self.tokens:
            raise ValueError("At least one token must be provided")
        
        # Parse years - support both 'year' (single) and 'years' (comma-separated) for backward compatibility
        self.years = [1935,1936,1937,1938,1939,1940,1941,1942,1943,1944,1945,1946,1947,1948,1949,1950,1951,1952,1953,1954,1955,1956,1957,1958,1959,1960,1961,1962,1963,1964,1965,1966,1967,1968,1969,1970,1971,1972,1973,1974,1975,1976,1977,1978,1979,1980,1981,1982,1983,1984,1985,1986,1987,1988,1989,1990,1991,1992,1993,1994,1995,1996,1997,1998,1999,2000,2001,2002,2003,2004,2005,2006,2007,2008,2009,2010,2011,2012,2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024]
        reversed(self.years)

        # Ensure years are valid
        if not self.years:
            raise ValueError("At least one year must be provided via 'year' or 'years' parameter")
        
        # Allow overriding parameters via command line
        self.params = self.default_params.copy()
        if format:
            self.params['format'] = format
        if country:
            self.params['country'] = country
        if per_page:
            self.params['per_page'] = per_page
        
        # Prepare list/state file paths for deduplication & resume support
        format_key = (self.params.get('format') or 'discogs').upper().replace(' ', '_')
        if len(self.years) == 1:
            format_key = f'{format_key}_YEAR_{self.years[0]}'
        else:
            # For multiple years, create a combined key
            years_str = 'all_years'
            format_key = f'{format_key}_YEARS_{years_str}'
        
        # Default to lists/vinyl.json for Vinyl format if list_file not specified
        if not list_file and self.params.get('format', '').lower() == 'vinyl':
            self.list_file = os.path.join('lists', 'vinyl.json')
        else:
            self.list_file = list_file or os.path.join('lists', f'{format_key}.json')
        self.state_file = state_file or os.path.join('lists', f'{format_key}_state.json')
        self.resume_from_state = self._to_bool(resume_from_state)
        self.existing_ids = set()
        # Per-year state tracking for parallel processing
        self.year_states = {}
        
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
        """Load existing release IDs from pre-built list files to avoid duplicates.
        Optimized to stream large JSON files efficiently."""
        if not self.list_file or not os.path.exists(self.list_file):
            self.logger.info(f'No existing list file found at {self.list_file}, starting fresh')
            return
        
        try:
            file_size = os.path.getsize(self.list_file)
            file_size_mb = file_size / (1024 * 1024)
            
            # For large files (>50MB), use streaming approach
            if file_size_mb > 50:
                self.logger.info(f'Loading existing IDs from large file ({file_size_mb:.1f} MB) - this may take a moment...')
                self._load_existing_items_streaming()
            else:
                # For smaller files, use standard JSON load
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
    
    def _load_existing_items_streaming(self):
        """Stream large JSON files to extract release_ids without loading entire file into memory."""
        try:
            # Try to use ijson for efficient streaming of large JSON files
            import ijson
            with open(self.list_file, 'rb') as f:
                parser = ijson.items(f, 'item')
                count = 0
                for item in parser:
                    release_id = item.get('release_id')
                    if release_id is not None:
                        self.existing_ids.add(str(release_id))
                    count += 1
                    if count % 100000 == 0:
                        self.logger.info(f'  Loaded {count:,} items, found {len(self.existing_ids):,} unique IDs...')
        except ImportError:
            # Fallback: Load normally but with progress updates for large files
            self.logger.info('ijson not available, loading file normally (this may take a while for very large files)...')
            self.logger.info('  Tip: Install ijson for faster loading: pip install ijson')
            with open(self.list_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if isinstance(data, list):
                total = len(data)
                for idx, item in enumerate(data):
                    release_id = item.get('release_id')
                    if release_id is not None:
                        self.existing_ids.add(str(release_id))
                    if (idx + 1) % 100000 == 0:
                        self.logger.info(f'  Processed {idx + 1:,} / {total:,} items ({100 * (idx + 1) / total:.1f}%)...')
            elif isinstance(data, dict):
                release_id = data.get('release_id')
                if release_id is not None:
                    self.existing_ids.add(str(release_id))

    def _load_progress(self):
        """Read per-year state from a state file if resume is enabled.
        This is now handled in start_requests() for parallel processing."""
        # State loading is now done in start_requests() to support per-year states
        # This method is kept for backward compatibility but does minimal work
        if not self.resume_from_state or not self.state_file:
            return
        
        if not os.path.exists(self.state_file):
            return
        
        # Just log that we'll load state in start_requests
        self.logger.info(f'State file found at {self.state_file}, will load per-year states in start_requests()')

    def _save_progress(self, year_index, genre_index, next_page):
        """Persist per-year progress so the spider can resume later with parallel processing."""
        if not self.resume_from_state or not self.state_file:
            return
        
        if year_index is None or not (0 <= year_index < len(self.years)):
            return
        
        try:
            # Initialize year_states if not exists
            if not hasattr(self, 'year_states'):
                self.year_states = {}
            
            year_key = str(self.years[year_index])
            
            # Update state for this specific year
            self.year_states[year_key] = {
                'year_index': year_index,
                'genre_index': genre_index if genre_index is not None else 0,
                'next_page': next_page if next_page else 1
            }
            
            # Save all year states atomically
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            # Use a temporary file and rename for atomic writes (better for concurrent access)
            temp_file = self.state_file + '.tmp'
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump({'year_states': self.year_states}, f, indent=2)
            
            # Atomic rename (works on Windows too)
            if os.path.exists(self.state_file):
                os.replace(temp_file, self.state_file)
            else:
                os.rename(temp_file, self.state_file)
        except Exception as exc:
            self.logger.warning(f'Failed to save progress to {self.state_file}: {exc}')

    def _clear_progress(self):
        """Remove progress file when all years are complete."""
        if not self.state_file or not os.path.exists(self.state_file):
            return
        
        # Check if all years are complete
        if hasattr(self, 'year_states'):
            all_complete = True
            for year in self.years:
                year_key = str(year)
                year_state = self.year_states.get(year_key, {})
                genre_idx = year_state.get('genre_index', 0)
                # Year is complete if genre_index >= len(genres) or no genres configured
                if self.genres and genre_idx < len(self.genres):
                    all_complete = False
                    break
            
            if not all_complete:
                return  # Don't clear if not all years are complete
        
        try:
            os.remove(self.state_file)
            self.logger.info(f'Removed state file {self.state_file} - all years completed')
        except OSError as exc:
            self.logger.warning(f'Failed to remove state file {self.state_file}: {exc}')
    
    def get_random_token(self):
        """Get a random token from the tokens array.
        Uses round-robin with randomization to better distribute load across tokens."""
        if not hasattr(self, '_token_index'):
            self._token_index = 0
        # Use round-robin with some randomization to avoid rate limits
        token = self.tokens[self._token_index]
        self._token_index = (self._token_index + 1) % len(self.tokens)
        return token
    
    def start_requests(self):
        """Generate initial requests for multiple years in parallel"""
        # Load per-year state if resuming
        if self.resume_from_state and self.state_file and os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    state_data = json.load(f)
                # Support both old format (single year) and new format (per-year state)
                if 'year_states' in state_data:
                    self.year_states = state_data.get('year_states', {})
                else:
                    # Migrate old format to new format
                    self.year_states = {}
                    if 'year_index' in state_data:
                        old_year_idx = state_data.get('year_index', 0)
                        old_genre_idx = state_data.get('genre_index', 0)
                        old_page = state_data.get('next_page', 1)
                        if 0 <= old_year_idx < len(self.years):
                            year_key = str(self.years[old_year_idx])
                            self.year_states[year_key] = {
                                'year_index': old_year_idx,
                                'genre_index': old_genre_idx,
                                'next_page': old_page
                            }
            except Exception as exc:
                self.logger.warning(f'Failed to load state file {self.state_file}: {exc}')
                self.year_states = {}
        else:
            self.year_states = {}
        
        if not hasattr(self, 'year_states'):
            self.year_states = {}
        
        # Generate requests for all years (or remaining years) in parallel
        requests_generated = 0
        for year_idx, year in enumerate(self.years):
            year_key = str(year)
            year_state = self.year_states.get(year_key, {})
            
            # Determine starting genre and page for this year
            genre_idx = year_state.get('genre_index', 0)
            start_page = year_state.get('next_page', 1)
            
            # Check if this year is already complete
            if self.genres and genre_idx >= len(self.genres):
                continue  # Skip completed years
            
            if not self.genres:
                # No genres - start with first page for this year
                request = self._build_request(year_idx, None, start_page)
                if request:
                    requests_generated += 1
                    yield request
            else:
                # Start with the current genre for this year
                request = self._build_request(year_idx, genre_idx, start_page)
                if request:
                    requests_generated += 1
                    yield request
        
        self.logger.info(f'Generated {requests_generated} initial requests for parallel processing')
        self.logger.info(f'Using token pool of {len(self.tokens)} tokens')
        self.logger.info(f'CONCURRENT_REQUESTS setting will determine parallelization level')
    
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
                'year': response.meta.get('year'),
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
            year = response.meta.get('year')
            per_page = pagination.get('per_page', 100)
            pages = pagination.get('pages', 1)
            
            year_info = f' (year: {year})' if year else ''
            if genre:
                self.logger.info(
                    f'Genre "{genre}"{year_info}: page {current_page} of {pages} - '
                    f'{len(data.get("results", []))} results'
                )
            else:
                self.logger.info(
                    f'Page {current_page} of {pages}{year_info} - Found {len(data.get("results", []))} results'
                )
            
            # Extract release URLs from results
            results = data.get('results', [])
            new_items = 0
            skipped_items = 0
            
            # Optimized duplicate checking: batch process and minimize set operations
            for result in results:
                release_id = result.get('id', '')
                if not release_id:
                    continue  # Skip items without ID
                
                release_id_str = str(release_id)
                
                # Fast duplicate check using set lookup (O(1))
                if release_id_str in self.existing_ids:
                    skipped_items += 1
                    continue
                
                # Add to existing_ids immediately to prevent duplicates within same batch
                self.existing_ids.add(release_id_str)
                
                # Create item only for new releases
                item = DiscogsItem()
                item['release_url'] = result.get('resource_url') or result.get('uri', '')
                item['release_id'] = release_id
                item['title'] = result.get('title', '')
                item['type'] = result.get('type', '')
                item['format'] = result.get('format', [])
                item['country'] = result.get('country', '')
                item['year'] = result.get('year', '')
                item['label'] = result.get('label', [])
                item['catalog_number'] = result.get('catno', '')
                
                new_items += 1
                yield item
            
            # Reduced logging frequency for better performance
            if skipped_items > 0:
                self.logger.debug(f'Skipped {skipped_items} duplicate items (total unique: {len(self.existing_ids):,})')
            if new_items > 0:
                self.logger.debug(f'Found {new_items} new items on this page')
            
            # Handle pagination - follow next page if available
            year_index = response.meta.get('year_index')
            if current_page < pages:
                next_page = current_page + 1
                self.logger.info(
                    f'Following next page {next_page} for genre {genre if genre else "N/A"}{year_info}'
                )
                self._save_progress(year_index, genre_index, next_page)
                request = self._build_request(year_index, genre_index, next_page)
                if request:
                    yield request
            else:
                # Current page/genre is complete - check for next genre or mark year complete
                if not self.genres or genre_index is None:
                    # No genres configured - this year is complete
                    self.logger.info(
                        f'Completed all pages for year {year}{year_info}'
                    )
                    # Mark year as complete by setting genre_index beyond range
                    self._save_progress(year_index, len(self.genres) if self.genres else None, None)
                elif genre_index is not None and genre_index + 1 < len(self.genres):
                    # Move to next genre for same year
                    next_genre_index = genre_index + 1
                    self.logger.info(
                        f'Completed genre "{genre}"{year_info}. Moving to next genre '
                        f'"{self.genres[next_genre_index]}"'
                    )
                    self._save_progress(year_index, next_genre_index, 1)
                    request = self._build_request(year_index, next_genre_index, 1)
                    if request:
                        yield request
                else:
                    # All genres done for current year - mark as complete
                    self.logger.info(
                        f'Completed all genres for year {year}{year_info}'
                    )
                    # Mark year as complete
                    self._save_progress(year_index, len(self.genres), None)
                
        except json.JSONDecodeError as e:
            self.logger.error(f'Failed to parse JSON response: {e}')
            self.logger.error(f'Response text: {response.text[:500]}')
        except Exception as e:
            self.logger.error(f'Error parsing response: {e}')

    def _build_request(self, year_index, genre_index, page):
        params = self.params.copy()
        
        # Add year to params
        if year_index is not None and isinstance(year_index, int):
            if 0 <= year_index < len(self.years):
                year_value = self.years[year_index]
                params['year'] = str(year_value)
            else:
                self.logger.warning(f'Year index {year_index} out of range')
                return None
        else:
            self.logger.warning(f'Invalid year index: {year_index}')
            return None
        
        # Add genre to params (optional - only if genres are configured and genre_index is provided)
        genre_value = None
        if self.genres and genre_index is not None and isinstance(genre_index, int):
            if 0 <= genre_index < len(self.genres):
                genre_value = self.genres[genre_index]
                params['genre'] = genre_value
            else:
                self.logger.warning(f'Genre index {genre_index} out of range')
                return None
        
        params['token'] = self.get_random_token()
        params['page'] = str(page)
        url = f"{self.base_url}?{urlencode(params)}"
        meta = {'page': page, 'year_index': year_index, 'genre_index': genre_index}
        if genre_value:
            meta['genre'] = genre_value
        if year_index is not None and year_index < len(self.years):
            meta['year'] = self.years[year_index]

        meta['zyte'] = True
        return scrapy.Request(
            url=url,
            callback=self.parse,
            errback=self.errback_http,
            meta=meta,
            dont_filter=True,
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
                    'year': request.meta.get('year'),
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
                'year': request.meta.get('year'),
                'timestamp': None
            }
            if error_entry not in self.not_found_urls:
                self.not_found_urls.append(error_entry)
            return
        
        # For other errors, log but don't track
        error_msg = str(failure.value) if failure.value else str(failure)
        self.logger.error(f'Request failed for {url}: {error_msg}')
    
    def closed(self, reason):
        """Called when the spider closes - save 404 URLs to JSON file and check completion"""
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
        
        # Check if all years are complete and clear progress if so
        self._clear_progress()

