"""Exercise the actual /ask route with the local models and current index."""
from fastapi.testclient import TestClient
from app import app, MISS
from ingest import ROOT

cases = [
    ('Where will recorded lectures be posted?', 'Page 13', 'Google Classroom'),
    ('How much is the final project worth?', 'Page 14', '35%'),
    ('When is the bootcamp scheduled to run?', 'Page 7', '30 March 2026'),
    ('What courses does ZAIO offer?', ROOT+'/programmes', 'Digital Marketing'),
    ('How many programmes are there?', ROOT+'/programmes', '15 programmes'),
    ('Who started ZAIO at the University of Cape Town?', ROOT+'/about', 'students started'),
    ('What is the capital of Japan?', None, None),
    ('Does ZAIO offer veterinary medicine?', None, None),
    ('What is the weather tomorrow in Mahikeng?', None, None),
]

if __name__ == '__main__':
    failures = 0
    with TestClient(app) as client, open('results.md','w',encoding='utf8') as report:
        print('# Local API evaluation','', 'Checks use the March 2026 handbook and the indexed ZAIO pages. Website content may change. Each positive check requires the expected source and a key phrase. Refusals require an exact match.', '',sep='\n',file=report)
        for q,ref,phrase in cases:
            result = client.post('/ask',json={'question':q}).raise_for_status().json()
            answer, source = result['answer'], result['source']
            passed = (result == MISS if not ref else
                      (source or '').endswith(ref) and phrase.lower() in answer.lower())
            failures += int(not passed)
            print(passed, q, result, flush=True)
            print('##',q,'\n\n',answer,'\n\nSource —',source or 'None','\n\n', 'PASS' if passed else 'FAIL','\n',file=report)
        print(f'{len(cases)-failures} of {len(cases)} passed.',file=report)
    raise SystemExit(bool(failures))
