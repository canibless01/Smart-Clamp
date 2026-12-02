"""Bounded threaded API serving for shared live streams; no raw URL/token logs."""
import os

def integer(name,default,minimum,maximum):
    value=str(os.environ.get(name,default))
    if not value.isdigit() or not minimum<=int(value)<=maximum:raise ValueError(name+' is outside its supported integer bounds')
    return int(value)

bind='0.0.0.0:'+str(integer('PORT',5000,1,65535))
workers=integer('GUNICORN_WORKERS',2,1,32)
threads=integer('GUNICORN_THREADS',8,2,128)
worker_class='gthread'
timeout=integer('GUNICORN_TIMEOUT',60,30,300)
keepalive=5
accesslog='-'
errorlog='-'
# Omit path, query, headers and bodies: opaque capabilities can appear in URLs.
access_log_format='request_id=%({x-request-id}o)s method=%(m)s status=%(s)s seconds=%(L)s'
