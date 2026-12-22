"""WSGI adapter for hosts such as PythonAnywhere. Configure variables before import.
For local use run app.py; WSGI hosts may not permit background workers.
"""
import io
import os
from http import HTTPStatus
from app import Handler, init, prune

init()

def application(environ, start_response):
    class Request(Handler):
        def response(self,status,data,typ="application/json; charset=utf-8",extra=None):
            import json
            if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
            headers=[("Content-Type",typ),("Content-Length",str(len(data))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),("Referrer-Policy","no-referrer"),("X-Frame-Options","DENY"),("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),("Permissions-Policy","camera=(), microphone=(), geolocation=()")]
            headers.extend((extra or {}).items())
            start_response(f"{status} {HTTPStatus(status).phrase}",headers)
            self.payload=data
    r=Request.__new__(Request)
    r.path=environ.get("PATH_INFO","/")+("?" + environ["QUERY_STRING"] if environ.get("QUERY_STRING") else "")
    r.headers={k[5:].replace("_","-").title():v for k,v in environ.items() if k.startswith("HTTP_")}
    r.headers["Content-Type"]=environ.get("CONTENT_TYPE","")
    r.headers["Content-Length"]=environ.get("CONTENT_LENGTH","0")
    r.rfile=environ["wsgi.input"]
    r.client_address=(environ.get("REMOTE_ADDR","unknown"),0)
    method=environ.get("REQUEST_METHOD","GET")
    if method=="GET": r.do_GET()
    elif method=="POST": r.do_POST()
    else: r.response(405,{"error":"Método no permitido."})
    return [r.payload]
