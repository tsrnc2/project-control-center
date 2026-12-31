#!/usr/bin/env python3
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from issue_metadata import all_pages, existing_name

ROOT=Path(__file__).resolve().parents[1]
TOKEN=os.environ['GITHUB_TOKEN']
REPO=os.environ['GITHUB_REPOSITORY']
BASE=f'https://api.github.com/repos/{REPO}'

def api(method,path,payload=None):
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(BASE+path,data=data,method=method)
    req.add_header('Accept','application/vnd.github+json')
    req.add_header('Authorization',f'Bearer {TOKEN}')
    req.add_header('X-GitHub-Api-Version','2022-11-28')
    if data is not None:
        req.add_header('Content-Type','application/json')
    with urllib.request.urlopen(req) as r:
        raw=r.read()
        return json.loads(raw) if raw else None

projects = json.loads((ROOT/'projects.json').read_text())['projects']
previous_slugs = {p['issue_slug']: p['id'] for p in projects
                  if p.get('issue_slug') and p['issue_slug'] != p['id']}
apply_migration = os.environ.get('APPLY_PROJECT_SLUG_MIGRATIONS') == 'true'

labels = json.loads((ROOT/'.github'/'labels.json').read_text())['labels']
milestones = json.loads((ROOT/'.github'/'milestones.json').read_text())['milestones']
existing = {label['name']: label for label in all_pages(api, '/labels')}
existing_ms = {ms['title']: ms for ms in all_pages(api, '/milestones?state=all')}
old_labels = {f'project:{slug}': f'project:{project_id}' for slug, project_id in previous_slugs.items()}
old_milestones = {f'Project: {slug}': f'Project: {project_id}' for slug, project_id in previous_slugs.items()}
# Check both collections for collisions before issuing any writes.
label_plan = [(label, *existing_name(existing, label['name'], old_labels.get(label['name']), apply_migration))
              for label in labels]
milestone_plan = [(ms, *existing_name(existing_ms, ms['title'], old_milestones.get(ms['title']), apply_migration))
                  for ms in milestones]

for label, source, name in label_plan:
    payload = {'color': label['color'], 'description': label.get('description', '')}
    if source in existing:
        api('PATCH', '/labels/'+urllib.parse.quote(source, safe=''), payload | {'new_name': name})
        print('updated label', name)
    else:
        api('POST', '/labels', payload | {'name': name})
        print('created label', name)

for ms, source, title in milestone_plan:
    payload={'title':title,'description':ms.get('description',''),'state':ms.get('state','open')}
    old=existing_ms.get(source)
    if old:
        api('PATCH',f"/milestones/{old['number']}",payload)
        print('updated milestone', title)
    else:
        api('POST','/milestones',payload)
        print('created milestone', title)
