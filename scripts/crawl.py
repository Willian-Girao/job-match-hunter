import argparse
from job_match_hunter.crawler.run_crawler import run_jobsearchapi_crawler

parser = argparse.ArgumentParser(description='')
parser.add_argument(
    '--source',
    type=str,
    choices=['jobsearchapi'],
    default='jobsearchapi',
    help='API the crawler will use to search for job listings.'
)
parser.add_argument(
    '--query',
    type=str,
    required=True,
    help='Term to be used in the job listings search.'
)

args = parser.parse_args()

if args.source == 'jobsearchapi':
    run_jobsearchapi_crawler(query=args.query)
else:
    raise ValueError(f'Value for `--source` not recognized.')