from pathlib import Path
import unittest, json, base64, hashlib
from unittest.mock import Mock
from last_bell import validate, check_file, PATH

BASE=Path(__file__).resolve().parent
FAKE='http://sprite.internal/v1/gateway/custom_api/test'

class LocalOnly(unittest.TestCase):
    def setUp(self):
        self.raw=(BASE/PATH).read_bytes()
        self.data=json.loads(self.raw)
        self.receipt=json.loads((BASE/'receipt.json').read_bytes())
        self.metadata=dict(type='file',name=PATH,path=PATH,encoding='base64',
            sha=hashlib.sha1(b'blob '+str(len(self.raw)).encode()+b'\0'+self.raw,usedforsecurity=False).hexdigest(),
            size=len(self.raw),content=base64.encodebytes(self.raw).decode())
    def test_receipt(self):
        get=Mock(return_value=self.metadata)
        current=json.loads(json.dumps(check_file(FAKE,get)))
        get.assert_called_once_with(FAKE+'/'+PATH)
        for k in ('source','result','closed','git_blob','file','records','synthetic','method'):
            self.assertEqual(current[k],self.receipt[k])
        self.assertEqual(current['result']['status'],'HOLD')
        self.assertEqual(current['result']['next'],'captions')
        self.assertEqual(sum(x['ok'] for x in current['result']['checks']),1)
    def test_retested(self):
        for issue in self.data['checks']:
            issue['labels'][0]['name']='release-v2'
            issue['state_reason']='completed'
        result=validate(self.data)[1]
        self.assertEqual(result['status'],'REVIEW')
        self.assertEqual(result['next'],'human sign-off')
    def test_duplicate(self):
        self.data['checks'][0]['number']=2
        with self.assertRaises(ValueError):validate(self.data)
    def test_unreadable(self):
        for k,v in [('type','symlink'),('size',2),('sha','a'*40),('name','other.json')]:
            with self.assertRaises(ValueError):check_file(FAKE,Mock(return_value={**self.metadata,k:v}))
    def test_extra_fields(self):
        self.data['checks'][0]['person']='fictional'
        with self.assertRaises(ValueError):validate(self.data)
    def test_missing_flag(self):
        self.data['synthetic']=False
        with self.assertRaises(ValueError):validate(self.data)
    def test_other_hosts(self):
        for dest in ('https://example.org',FAKE+'/../another',FAKE+'?query=bad'):
            get=Mock()
            with self.assertRaises(ValueError):check_file(dest,get)
            get.assert_not_called()
if __name__=='__main__':unittest.main()
