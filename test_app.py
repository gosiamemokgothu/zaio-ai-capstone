import json
import unittest
from unittest.mock import patch
from pathlib import Path
from fastapi.testclient import TestClient
from app import app, MISS, citation, Assistant
from ingest import clean_page, chunks, records, ROOT

client = TestClient(app)


class Tests(unittest.TestCase):
    def test_clean(self):
        html = '<main><nav>skip</nav><p>Course</p><footer>skip</footer><script>skip</script></main>'
        self.assertEqual(clean_page(html,ROOT)[0],'Course')

    def test_scope(self):
        html = '<a href="/about">About</a><a href="https://example.org/about">Other</a>'
        self.assertEqual(clean_page(html,ROOT)[1],[ROOT+'/about'])

    def test_overlap(self):
        self.assertEqual(list(chunks('a b c d e',3,1)),['a b c','c d e'])

    def test_metadata(self):
        rows = records([('Handbook',2,'text'),('Website',ROOT,'text')])
        self.assertEqual(list(map(citation,rows)),['Student Handbook - Page 2',ROOT])

    def test_missing_source(self):
        with self.assertRaises(ValueError):
            records([('Handbook',1,'page')])

    def test_invalid_input(self):
        for body in [{},{'question':'  '},{'question':'x'*501}]:
            self.assertEqual(client.post('/ask',json=body).status_code,422)

    @patch('app.engine')
    def test_endpoint(self, mock):
        mock.return_value.ask.return_value = MISS
        response = client.post('/ask',json={'question':'  Unknown?  '})
        self.assertEqual(response.json(), MISS)
        mock.return_value.ask.assert_called_once_with('Unknown?')

    def test_abstention(self):
        a = Assistant.__new__(Assistant)
        a.retrieve = lambda q: []
        self.assertEqual(a.ask('unknown'), {'answer':'I could not find that information in the available knowledge base.', 'source':None})

    def test_workflow_mapping(self):
        flow = json.loads(Path('workflow.json').read_text())
        webhook, request = flow['nodes']
        self.assertEqual(webhook['parameters']['responseMode'],'lastNode')
        self.assertIn('$json.body.question',str(request['parameters']))
        self.assertEqual(flow['connections'][webhook['name']]['main'][0][0]['node'],request['name'])
