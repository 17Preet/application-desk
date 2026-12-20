import unittest
import app
import tempfile
import threading
import urllib.request as http
from urllib.parse import urlencode

class TestHTTP(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = app.DB
            app.DB = app.Path(tmp)/'test.db'
            with app.closing(app.sqlite3.connect(app.DB)) as db:
                app.init(db)
            server = app.HTTPServer(('127.0.0.1',0),app.Handler)
            worker = threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            def request(path, **fields):
                data = urlencode(dict(token=app.TOKEN,**fields)).encode() if fields else None
                with http.urlopen('http://127.0.0.1:'+str(server.server_port)+path,data,timeout=4) as res:
                    return res.read().decode()
            try:
                self.assertIn('Application Desk',request('/'))
                self.assertIn('Demo',request('/add',company='Demo',role='Python',applied='2025-01-01'))
                request('/stage',id=1,stage='Offer')
                self.assertIn('Demo',request('/?stage=Offer'))
                self.assertNotIn('Demo',request('/?q=absent'))
                self.assertIn('Demo,Python,2025-01-01,Offer',request('/export'))
                self.assertNotIn('Demo',request('/delete',id=1))
            finally:
                server.shutdown()
                server.server_close()
                app.DB = old
