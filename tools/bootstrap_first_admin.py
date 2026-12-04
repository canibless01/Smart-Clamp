"""Explicit privileged first-admin bootstrap. Default dry run; never creates an Auth account."""
import argparse,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'apps/api'))
from app import create_app
from app.db import transaction,DomainError
from app.staff_access import bootstrap
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--user-id',required=True);p.add_argument('--apply',action='store_true');args=p.parse_args()
 try:
  app=create_app()
  with app.app_context(),transaction() as c:result=bootstrap(c,args.user_id,args.apply)
  print('Applied first-admin bootstrap.' if result['applied'] else 'Dry run passed; no role was changed. Add --apply to bootstrap this exact account.')
  print('Account:',result['user_id'])
 except DomainError as e:raise SystemExit(e.message)
