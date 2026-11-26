"""Adapt the local preview runner's host and port options to Uvicorn."""
import argparse
import os
import uvicorn

p=argparse.ArgumentParser()
p.add_argument('--host',default='127.0.0.1')
p.add_argument('--port',type=int,default=int(os.getenv('PORT','3000')))
p.add_argument('--strictPort',action='store_true')
args=p.parse_args()
uvicorn.run('app:app',host=args.host,port=args.port)
