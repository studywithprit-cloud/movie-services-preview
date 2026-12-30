import json
import threading
import unittest
from http.client import HTTPConnection
from catalog import HTTPServer, Handler, connect


class TestAPI(unittest.TestCase):
    def setUp(self):
        server=HTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=self.run_server,args=(server,),daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        self.client=HTTPConnection(*server.server_address,timeout=4)

    def run_server(self,server):
        server.db=connect()
        try:
            server.serve_forever(0.02)
        finally:
            server.db.close()

    def request(self,path,body=None,status=200):
        self.client.request("GET" if body is None else "POST",path,json.dumps(body) if body else None,{"Content-Type":"application/json"})
        response=self.client.getresponse()
        data=json.load(response)
        self.assertEqual(response.status,status)
        return data

    def test_search(self):
        self.assertEqual(len(self.request("/films?q=AMber")),2)
        self.assertEqual(self.request("/films?q=nothing"),[])

    def test_order(self):
        for i in [1,2]:
            self.request("/list",{"id":i,"stars":i})
        self.assertEqual([r["id"] for r in self.request("/ranking")],[2,1])

    def test_reminder(self):
        self.request("/list",{"id":1,"due":"2030-01-01"})
        self.request("/list",{"id":1,"stars":3})
        self.assertEqual(self.request("/reminders")[0]["stars"],3)
        self.request("/list",{"id":1,"due":None})
        self.assertEqual(self.request("/reminders"),[])

    def test_invalid(self):
        self.request("/list",{"id":1,"due":"2030-02-29"},400)
        self.request("/list",{"id":1,"stars":True},400)
        self.request("/list",{"id":20,"stars":3},404)
        self.assertEqual(self.request("/ranking"),[])
