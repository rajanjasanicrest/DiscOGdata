# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy


class DiscogsItem(scrapy.Item):
    # define the fields for your item here like:
    release_url = scrapy.Field()
    release_id = scrapy.Field()
    title = scrapy.Field()
    type = scrapy.Field()
    format = scrapy.Field()
    country = scrapy.Field()
    year = scrapy.Field()
    label = scrapy.Field()
    catalog_number = scrapy.Field()
    pass


class HDCDReleaseItem(scrapy.Item):
    # Release fields
    release_url = scrapy.Field()
    release = scrapy.Field()  # Full release data or title
    release_code = scrapy.Field()  # Release ID as string
    label = scrapy.Field()
    release_date = scrapy.Field()
    genre = scrapy.Field()
    style = scrapy.Field()
    format = scrapy.Field()
    country = scrapy.Field()
    tracklist = scrapy.Field()
    available_copies = scrapy.Field()  # num_for_sale
    available_low_price = scrapy.Field()  # lowest_price
    credits = scrapy.Field()  # extraartists
    have = scrapy.Field()  # community.have
    want = scrapy.Field()  # community.want
    average_rating = scrapy.Field()  # community.rating.average
    low = scrapy.Field()  # Price stats (if available)
    median = scrapy.Field()  # Price stats (if available)
    high = scrapy.Field()  # Price stats (if available)
    identifiers = scrapy.Field()
    companies = scrapy.Field()
    
    # Artist fields
    artist = scrapy.Field()  # Artist name
    artist_code = scrapy.Field()  # Artist ID as string
    artist_profile = scrapy.Field()
    band_members = scrapy.Field()  # groups or members
    artist_images_urls = scrapy.Field()  # For pipeline
    image_urls = scrapy.Field()  # Release images for pipeline
    
    # Processed by pipeline
    images = scrapy.Field()  # S3 URLs for release images
    artist_images = scrapy.Field()  # S3 URLs for artist images
    
    # Additional
    notes = scrapy.Field()

