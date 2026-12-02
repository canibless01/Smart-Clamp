"""Real isolated Auth/API smoke: two live streams must not block login. No secrets printed."""
import argparse,json,os,pathlib,subprocess,sys,tempfile,time
import requests
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'apps/api/tests'))
from test_api import LiveIntegration

def run(config,port):
    os.environ['SMARTCLAMP_QA_CONFIG']=str(config)
    LiveIntegration.setUpClass();test=LiveIntegration();test.setUp();streams=[];process=None
    try:
        user=test.user('homeowner')
        with tempfile.TemporaryDirectory(prefix='smartclamp-serving-qa-') as directory:
            work=pathlib.Path(directory);settings=work/'settings.json';settings.touch(mode=0o600);settings.write_text(json.dumps(test.settings))
            (work/'qa_wsgi.py').write_text("import json,pathlib\nfrom app import create_app\napp=create_app(json.loads(pathlib.Path(__file__).with_name('settings.json').read_text()))\n")
            env=dict(os.environ,PORT=str(port),GUNICORN_WORKERS='1',GUNICORN_THREADS='4')
            log=work/'server.log'
            with log.open('w') as output:
                process=subprocess.Popen([str(root/'.venv/bin/gunicorn'),'--config',str(root/'apps/api/gunicorn.conf.py'),'--pythonpath',str(work),'qa_wsgi:app'],cwd=root/'apps/api',env=env,stdout=output,stderr=subprocess.STDOUT)
                base='http://127.0.0.1:'+str(port);deadline=time.monotonic()+20
                while True:
                    if process.poll() is not None:raise RuntimeError('QA serving process failed to start; inspect configuration locally')
                    try:
                        if requests.get(base+'/api/v1/health',timeout=1).status_code==200:break
                    except requests.RequestException:pass
                    if time.monotonic()>deadline:raise RuntimeError('QA API did not become ready')
                    time.sleep(.1)
                for _ in range(2):
                    response=requests.get(base+'/api/v1/users/me/live',headers={'Authorization':'Bearer '+user['token']},stream=True,timeout=(2,8))
                    if response.status_code!=200 or 'text/event-stream' not in response.headers.get('Content-Type',''):raise RuntimeError('Live stream did not start')
                    streams.append(response)
                started=time.monotonic();login=requests.post(base+'/api/v1/auth/login',json={'phone':user['phone'],'password':user['password']},timeout=8)
                if login.status_code!=200 or time.monotonic()-started>5:raise RuntimeError('Two live streams blocked ordinary sign-in')
                marker='qa-private-capability-marker'
                if requests.get(base+'/api/v1/health?status_token='+marker,timeout=2).status_code!=200:raise RuntimeError('Concurrent health request failed')
                for response in streams:response.close()
                streams=[]
                process.terminate()
                try:process.wait(timeout=8)
                except subprocess.TimeoutExpired:process.kill();process.wait()
            content=log.read_text()
            if marker in content or user['token'] in content or '/api/v1/' in content:raise RuntimeError('Serving logs exposed raw request information')
            if 'request_id=' not in content:raise RuntimeError('Safe request metadata was not logged')
            print('Passed: two real live streams, concurrent sign-in/health, and access logs without URLs or bearer tokens.')
    finally:
        for response in streams:response.close()
        if process and process.poll() is None:process.terminate();process.wait(timeout=10)
        LiveIntegration.tearDownClass()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=pathlib.Path,required=True);parser.add_argument('--port',type=int,default=18560);args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Use an unreserved user port')
    run(args.config,args.port)
