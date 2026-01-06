import subprocess
from multiprocessing import Pool, cpu_count

def run_year(year):
    subprocess.run([
        'scrapy', 'crawl', 'discogs',
        '-a', f'year={year}',
        '-o', f'lists/vinyl_{year}.json'
    ])

if __name__ == "__main__":
    years = range( 2025, 2026)
    workers = min(4, cpu_count())  # be conservative

    with Pool(workers) as pool:
        pool.map(run_year, years)
