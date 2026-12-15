import argparse
from job_match_hunter.crawler.jobsearchapi_crawler import search_jobs
from job_match_hunter.data_layer.table_manager import create_table_4_crawler, insert_into_table_crawler

parser = argparse.ArgumentParser(description='')
parser.add_argument(
    '--query',
    type=str,
    required=True,
    help='Term to be used in the job listings search.'
)

args = parser.parse_args()

# Create database table.

create_table_4_crawler()

# Crawl through the API and filter viable job descriptions.

db_entries = search_jobs(query=args.query)

# Insert found job descriptions in the database table.

print("\n> inserting processed results to database...")
insert_into_table_crawler(db_entries)