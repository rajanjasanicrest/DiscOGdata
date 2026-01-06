# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html

import os
import json
import threading
import scrapy
from itemadapter import ItemAdapter
from scrapy.pipelines.images import ImagesPipeline


class DiscogsProjectPipeline:
    def process_item(self, item, spider):
        return item


class CleanS3ImagesPipeline(ImagesPipeline):

    def get_media_requests(self, item, info):
        media_requests = []
        # Store origin type in meta for each URL
        for idx, url in enumerate(item.get('image_urls', [])):
            media_requests.append(scrapy.Request(url, meta={'origin': 'release', 'index': idx, 'cloudscraper_attempts': 0, 'zyte': False}))
        for idx, url in enumerate(item.get('artist_images_urls', [])):
            media_requests.append(scrapy.Request(url, meta={'origin': 'artist', 'artist': item.get('artist', ''), 'index': idx, 'cloudscraper_attempts': 0, 'zyte': False}))
        return media_requests

    def file_path(self, request, response=None, info=None, *, item=None):
        artist = request.meta.get('artist', '')
        origin = request.meta.get('origin')
        index = request.meta.get('index')
        extension = os.path.splitext(request.url)[-1].split('?')[0]

        if origin == 'artist':
            filename = f"{item.get('artist_code', 'unknown')}_{origin}_{index}{extension}"
            return f"{origin}s/{artist.lower().replace(' ', '_')}/{filename}"
        else:
            filename = f"{item.get('release_code', 'unknown')}_{origin}_{index}{extension}"
            return f"{origin}s/{filename}"

    def item_completed(self, results, item, info):
        release_urls = []
        artist_urls = []

        for success, image_info in results:
            if success:
                path = image_info.get('path')
                s3_url = f"https://salient-discogs-scrap.s3.us-east-2.amazonaws.com/{path}"
                if 'release' in path:
                    release_urls.append(s3_url)
                elif 'artist' in path:
                    artist_urls.append(s3_url)

        item['images'] = release_urls
        item['artist_images'] = artist_urls

        item.pop('image_urls', None)
        item.pop('artist_images_urls', None)

        return item


class JsonAppendPipeline:
    """
    Pipeline that appends items to a JSONL (JSON Lines) file.
    Each item is written as a single line, making it efficient for large datasets.
    Uses file locking to ensure thread-safe writes.
    Supports splitting files when they reach a maximum number of items (default: 200,000).
    """
    
    def __init__(self, output_file, max_items_per_file=200000):
        self.base_output_file = output_file
        self.max_items_per_file = max_items_per_file
        self.lock = threading.RLock()  # Use reentrant lock to allow nested calls
        self.items_buffer = []  # Buffer to store items before writing
        self.buffer_size = 100  # Write to file every N items
        self.current_file = None  # Current file being written to
        self.current_file_part = None  # Current part number
        self.items_in_current_file = 0  # Count of items in current file
        self.spider = None  # Store spider reference for logging
        
    @classmethod
    def from_crawler(cls, crawler):
        # Get output file from spider or use default
        # Default to .jsonl extension if not specified
        output_file = getattr(crawler.spider, 'output_file', 'data/HDCD.jsonl')
        # If output_file has .json extension, change it to .jsonl
        if output_file.endswith('.json') and not output_file.endswith('.jsonl'):
            output_file = output_file[:-5] + '.jsonl'
        
        # Get max_items_per_file from spider settings or use default
        max_items = getattr(crawler.spider, 'max_items_per_file', 200000)
        return cls(output_file, max_items)
    
    def _get_file_path(self, part_number):
        """Generate file path for a specific part number
        Part 1 uses the original filename, part 2+ use _partN suffix
        """
        base_dir = os.path.dirname(self.base_output_file)
        base_name = os.path.basename(self.base_output_file)
        name_without_ext = os.path.splitext(base_name)[0]
        ext = os.path.splitext(base_name)[1]
        
        if part_number == 1:
            # Part 1 uses the original filename
            return os.path.join(base_dir, base_name) if base_dir else base_name
        else:
            # Part 2+ use _partN suffix
            return os.path.join(base_dir, f"{name_without_ext}_part{part_number}{ext}") if base_dir else f"{name_without_ext}_part{part_number}{ext}"
    
    def _find_current_file(self):
        """Find the current file to write to by checking existing files
        Returns: (file_path, part_number, items_count)
        """
        part_num = 1
        while True:
            file_path = self._get_file_path(part_num)
            
            if not os.path.exists(file_path):
                # This part doesn't exist yet, use it
                return file_path, part_num, 0
            
            # File exists, check if it's full
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    line_count = sum(1 for _ in f)
                if line_count < self.max_items_per_file:
                    # This file has space
                    return file_path, part_num, line_count
                # File is full, check next part
                part_num += 1
            except Exception as e:
                # Error reading file, assume it's corrupted or empty, use it
                if self.spider and hasattr(self.spider, 'logger'):
                    self.spider.logger.warning(f"Error reading {file_path}: {e}, will use it anyway")
                else:
                    print(f"Warning: Error reading {file_path}: {e}, will use it anyway")
                return file_path, part_num, 0
            
            # Safety limit to prevent infinite loops
            if part_num > 1000:
                raise Exception(f"Too many file parts (>1000), something went wrong")
    
    def _switch_to_next_file(self):
        """Switch to the next file part"""
        if self.current_file_part is None:
            self.current_file_part = 1
        else:
            self.current_file_part += 1
        
        self.current_file = self._get_file_path(self.current_file_part)
        self.items_in_current_file = 0
        
        # Ensure directory exists
        output_dir = os.path.dirname(self.current_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
    
    def open_spider(self, spider):
        """Called when the spider is opened"""
        self.spider = spider  # Store spider reference for logging
        
        # Find the current file to write to
        self.current_file, self.current_file_part, self.items_in_current_file = self._find_current_file()
        
        # Ensure the directory exists
        output_dir = os.path.dirname(self.current_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        # Log which file we're writing to
        if hasattr(spider, 'logger'):
            spider.logger.info(f'Writing to file: {self.current_file} (part {self.current_file_part}, {self.items_in_current_file} items already)')
    
    def process_item(self, item, spider):
        """Process item and append to JSONL file"""
        adapter = ItemAdapter(item)
        item_dict = dict(adapter)
        
        # Add to buffer
        with self.lock:
            self.items_buffer.append(item_dict)
            
            # Write to file when buffer reaches threshold
            if len(self.items_buffer) >= self.buffer_size:
                self._flush_buffer()
        
        return item
    
    def close_spider(self, spider):
        """Called when the spider is closed - flush any remaining items"""
        with self.lock:
            self._flush_buffer()
    
    def _flush_buffer(self):
        """Write buffered items to JSONL file (one JSON object per line)"""
        if not self.items_buffer:
            return
        
        try:
            # Check if we need to switch to next file
            if self.items_in_current_file + len(self.items_buffer) > self.max_items_per_file:
                # Current file would exceed limit, split items across files
                remaining_space = self.max_items_per_file - self.items_in_current_file
                
                # Write items that fit in current file
                if remaining_space > 0:
                    items_for_current = self.items_buffer[:remaining_space]
                    with open(self.current_file, 'a', encoding='utf-8') as f:
                        for item_dict in items_for_current:
                            json_line = json.dumps(item_dict, ensure_ascii=False)
                            f.write(json_line + '\n')
                    
                    self.items_in_current_file += len(items_for_current)
                    self.items_buffer = self.items_buffer[remaining_space:]
                
                # Switch to next file
                old_file = self.current_file
                self._switch_to_next_file()
                if self.spider and hasattr(self.spider, 'logger'):
                    self.spider.logger.info(f'Switched to new file: {self.current_file} (part {self.current_file_part}) after {self.max_items_per_file} items in {old_file}')
                else:
                    print(f'Switched to new file: {self.current_file} (part {self.current_file_part}) after {self.max_items_per_file} items in {old_file}')
            
            # Write remaining items to current file
            if self.items_buffer:
                with open(self.current_file, 'a', encoding='utf-8') as f:
                    for item_dict in self.items_buffer:
                        json_line = json.dumps(item_dict, ensure_ascii=False)
                        f.write(json_line + '\n')
                
                self.items_in_current_file += len(self.items_buffer)
                self.items_buffer = []
            
        except Exception as e:
            # If write fails, keep items in buffer for retry
            # Log error if possible
            print(f"Error writing to {self.current_file}: {e}")
            raise