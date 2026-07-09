import os

os.environ['SEED_DEMO_DATA'] = 'false'

from app import create_app
from app.seeders.demo import seed_demo_data


app = create_app()

with app.app_context():
    summary = seed_demo_data(force=True)
    print(summary)
