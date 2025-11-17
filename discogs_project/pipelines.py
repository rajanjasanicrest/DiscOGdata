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
    """
    
    def __init__(self, output_file):
        self.output_file = output_file
        self.lock = threading.RLock()  # Use reentrant lock to allow nested calls
        self.items_buffer = []  # Buffer to store items before writing
        self.buffer_size = 10  # Write to file every N items
        
    @classmethod
    def from_crawler(cls, crawler):
        # Get output file from spider or use default
        # Default to .jsonl extension if not specified
        output_file = getattr(crawler.spider, 'output_file', 'data/HDCD.jsonl')
        # If output_file has .json extension, change it to .jsonl
        if output_file.endswith('.json') and not output_file.endswith('.jsonl'):
            output_file = output_file[:-5] + '.jsonl'
        return cls(output_file)
    
    def open_spider(self, spider):
        """Called when the spider is opened"""
        # Ensure the directory exists
        output_dir = os.path.dirname(self.output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
    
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
            # Append items to JSONL file (one line per item)
            # JSONL format: each line is a valid JSON object
            with open(self.output_file, 'a', encoding='utf-8') as f:
                for item_dict in self.items_buffer:
                    # Write each item as a single JSON line
                    json_line = json.dumps(item_dict, ensure_ascii=False)
                    f.write(json_line + '\n')
            
            # Clear buffer
            items_written = len(self.items_buffer)
            self.items_buffer = []
            
            # Log success (if we have access to logger)
            # Note: We can't easily access spider.logger here, so we'll skip logging
            
        except Exception as e:
            # If write fails, keep items in buffer for retry
            # Log error if possible
            print(f"Error writing to {self.output_file}: {e}")
            raise