# Discogs Scraper

A Scrapy project to fetch release URLs and metadata from the Discogs API.

## Installation

1. Activate your virtual environment:
```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage (with default parameters from curl command)

```bash
scrapy crawl discogs
```

### Custom Parameters

You can override the default parameters via command line arguments:

```bash
# Change format
scrapy crawl discogs -a format=Vinyl

# Change country
scrapy crawl discogs -a country=UK

# Change per_page
scrapy crawl discogs -a per_page=50

# Provide multiple tokens (comma-separated) - tokens are randomly selected for each request
scrapy crawl discogs -a tokens=TOKEN1,TOKEN2,TOKEN3

# Combine multiple parameters
scrapy crawl discogs -a format=CD -a country=US -a per_page=200
```

### Token Management

The spider uses an array of tokens and randomly selects one for each API request. This helps distribute the load and avoid rate limiting.

**To add more tokens:**
1. Edit `discogs_project/spiders/discogs_spider.py`
2. Add tokens to the `tokens` array:
```python
tokens = [
    'token1_here',
    'token2_here',
    'token3_here',
]
```

**Or provide tokens via command line:**
```bash
scrapy crawl discogs -a tokens=token1,token2,token3
```

### Output Formats

Save results to JSON:
```bash
scrapy crawl discogs -o releases.json
```

Save results to CSV:
```bash
scrapy crawl discogs -o releases.csv
```

Save results to JSON Lines:
```bash
scrapy crawl discogs -o releases.jl
```

## Default Parameters

- **format**: HDCD
- **country**: US
- **per_page**: 100
- **tokens**: Array of tokens (default includes one token from your curl command)

## Output Fields

Each item contains:
- `release_url`: The API resource URL for the release
- `release_id`: Discogs release ID
- `title`: Release title
- `type`: Type of release (release, master, etc.)
- `format`: List of formats
- `country`: Country of release
- `year`: Release year
- `label`: List of labels
- `catalog_number`: Catalog number

## Spiders

### 1. `discogs` - Search Spider
Fetches release URLs from Discogs search API based on query parameters.

**Usage:**
```bash
scrapy crawl discogs -o releases.json
```

### 2. `hdcd_releases` - Detailed Release Spider
Fetches detailed release and artist information from release URLs.

**Usage:**
```bash
# Use default input file (lists/HDCD.json)
scrapy crawl hdcd_releases -o detailed_releases.json

# Specify custom input file
scrapy crawl hdcd_releases -a input_file=path/to/releases.json -o detailed_releases.json

# Provide custom tokens
scrapy crawl hdcd_releases -a tokens=token1,token2,token3 -o detailed_releases.json
```

**Input Format:**
The spider expects a JSON file with release URLs. Format can be:
- Array of objects: `[{"release_url": "...", ...}, ...]`
- Single object: `{"release_url": "...", ...}`

**Output Fields:**
- Release data: release_url, release, release_code, label, release_date, genre, style, format, country, tracklist, available_copies, available_low_price, credits, have, want, average_rating, identifiers, companies, notes
- Artist data: artist, artist_code, artist_profile, band_members
- Images: images (S3 URLs for release images), artist_images (S3 URLs for artist images)

**Pipeline:**
The `hdcd_releases` spider uses `CleanS3ImagesPipeline` to:
- Download release and artist images
- Upload to S3
- Replace image URLs with S3 URLs in the final output

## Notes

- The `discogs` spider automatically handles pagination and will fetch all pages
- **Token rotation**: Each request uses a randomly selected token from the tokens array
- Rate limiting is configured with a 1 second delay between requests
- AutoThrottle is enabled to respect API rate limits
- Adding multiple tokens helps distribute API load and avoid rate limiting
- The `hdcd_releases` spider fetches both release and artist details in sequence
- Images are processed through the pipeline and uploaded to S3

