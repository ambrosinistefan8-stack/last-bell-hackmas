"""Last Bell. Offline by default. One read via the Fly Sprites Custom API connector."""
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

CHECKS = ("keyboard", "captions", "offline")
VERSION = "release-v2"
PATH = "three-checks.json"

def assess(items):
    if not isinstance(items, list) or len(items) >= 100:
        raise ValueError("A single complete page of fewer than 100 issues is required.")
    seen = set()
    for issue in items:
        if not isinstance(issue, dict):
            raise ValueError("Unexpected issue.")
        number = issue.get("number")
        if type(number) is not int or number <= 0 or number in seen:
            raise ValueError("Invalid or duplicate number.")
        seen.add(number)
        if not isinstance(issue.get("labels"), list) or not all(
                isinstance(x, dict) and isinstance(x.get("name"), str) and x["name"].strip()
                for x in issue["labels"]):
            raise ValueError("Unexpected labels.")
    rows = []
    for gate in CHECKS:
        evidence, excluded = [], []
        for issue in items:
            tags = {x["name"].strip().lower() for x in issue["labels"]}
            if gate not in tags:
                continue
            if "pull_request" in issue:
                excluded.append((issue["number"], "pull request"))
                continue
            releases = {v for v in tags if v and v.startswith("release-")}
            if VERSION not in releases:
                excluded.append((issue["number"], "other version" if releases else "missing version"))
                if not releases or issue.get("state") == "open":
                    evidence.append((issue["number"], "verify scope"))
                continue
            number = issue["number"]
            if type(number) is not int or number <= 0:
                raise ValueError("Unusable issue identifier.")
            if len(releases) != 1 or len(tags.intersection(CHECKS)) != 1:
                reason = "ambiguous labels"
            elif issue.get("state") == "open":
                reason = "unresolved"
            elif issue.get("state") != "closed" or issue.get("state_reason") != "completed":
                reason = "completion unconfirmed"
            else:
                reason = "completed"
            evidence.append((number, reason))
        if not evidence:
            action = "Request a check for this version"
        elif any(reason != "completed" for number, reason in evidence):
            action = "Resolve the flagged issues, then retest"
        else:
            action = "Review evidence before release"
        rows.append({"check": gate, "evidence": evidence, "excluded": excluded, "next": action,
                     "ok": bool(evidence) and all(r == "completed" for _, r in evidence)})
    return {"version": VERSION, "status": "REVIEW" if all(r["ok"] for r in rows) else "HOLD",
            "next": next((r["check"] for r in rows if not r["ok"]), "human sign-off"), "checks": rows}

def validate(payload):
    """Bind the reader to statement records, never raw arbitrary issue or user data."""
    if not isinstance(payload,dict) or set(payload)!= {'schema','synthetic','checks'}:
        raise ValueError('Invalid fixture')
    if payload['schema']!='last-bell/v1' or payload['synthetic'] is not True:
        raise ValueError('Only labelled synthetic checks')
    checks=payload['checks']
    if not isinstance(checks,list) or len(checks)!=3:raise ValueError('Expected three checks')
    for item in checks:
        if not isinstance(item,dict) or set(item)!={'number','state','state_reason','labels'}:
            raise ValueError('Unexpected record')
        if item['state'] not in ('open','closed') or item['state_reason'] not in (None,'completed','not_planned','reopened'):
            raise ValueError('Unexpected state')
        if not isinstance(item['labels'],list) or len(item['labels'])!=2:raise ValueError('Unexpected label count')
        allowed={'keyboard','captions','offline','release-v1','release-v2'}
        if not all(isinstance(label,dict) and set(label)=={'name'} and label['name'] in allowed for label in item['labels']):
            raise ValueError('Unexpected tag')
    result=assess(checks)
    if set(x['number'] for x in checks)!={1,2,3}:raise ValueError('Unexpected check number')
    return checks,result


class StopRedirects(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def read_once(url):
    req=Request(url,headers={'Accept':'application/vnd.github+json','User-Agent':'LastBell-demo'})
    with build_opener(ProxyHandler({}),StopRedirects()).open(req,timeout=12) as response:
        raw=response.read(32769)
        if response.status!=200 or len(raw)>32768:
            raise ValueError('Response incomplete')
        return json.loads(raw)


def check_file(gateway,get=read_once):
    # The connector base must point to /repos/OWNER/last-bell-hackmas/contents.
    if not re.fullmatch(r'http://sprite\.internal/v1/gateway/custom_api/[a-zA-Z0-9_-]{1,100}',gateway):
        raise ValueError('Unexpected gateway')
    data=get(gateway+'/'+PATH)
    if (data.get('type')!='file' or data.get('path')!=PATH or data.get('name')!=PATH
        or data.get('encoding')!='base64' or not re.fullmatch(r'[a-f0-9]{40}',data.get('sha',''))
        or type(data.get('size')) is not int or not 0<data['size']<=4096):
        raise ValueError('Not the demo file')
    raw=base64.b64decode(''.join(data['content'].splitlines()),validate=True)
    if len(raw)!=data['size']:raise ValueError('Incomplete file')
    blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw,usedforsecurity=False).hexdigest()
    if blob!=data['sha']:raise ValueError('Wrong Git object')
    checks,result=validate(json.loads(raw))
    return {'source':'GitHub Contents via Fly Sprites Custom API','synthetic':True,
        'retrieved_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'file':PATH,'git_blob':blob,'method':'GET',
        'records':len(checks),'closed':sum(c['state']=='closed' for c in checks),'result':result}


if __name__=='__main__':
    try:
        if len(sys.argv)==1:
            checks,decision=validate(json.loads(Path(__file__).with_name(PATH).read_bytes()))
            receipt={'source':'offline file','synthetic':True,'result':decision}
        elif sys.argv[1:]==['--gateway-stdin']:
            receipt=check_file(sys.stdin.readline().strip().rstrip('/'))
        else:
            raise ValueError('Unknown arguments')
        print(json.dumps(receipt,indent=2))
    except HTTPError as err:
        sys.exit('HOLD. Gateway HTTP '+str(err.code)+'.')
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as err:
        sys.exit('HOLD. No verifiable receipt. '+type(err).__name__)
