"""Offline Live contract regressions. No Source requests or publishing.

Run before each collection using the exact pinned build code and registry.
Fixtures are literal public posting fields, not current service observations.
"""
import argparse
from datetime import datetime
from html import escape
import json
from pathlib import Path
import sys
import tempfile

ROWS = {'0': {'anticipated_end_date_text': 'December 23, 2026', 'bed_or_space_reduction_text': 'No Physician on site due to recruitment. 12 hour VEP coverage only. November 25 (8 pm) - November 26 (8 am), November 26 (8 pm) - November 27 (8 am), November 30 (8 pm) - December 1 (8 am), December 1 (8 pm) - December 2 (8 am), December 2 (8 pm) - December 3 (8 am), December 3 (8 pm) - December 4 (8 am), December 7 (8 pm) - December 8 (8 am), December 8 (8 pm) - December 9 (8 am), December 9 (8 pm) - December 10 (8 am), December 10 (8 pm) - December 11 (8 am), December 14 (8 pm) - December 15 (8 am), December 15 (8 pm) - December 16 (8 am), December 16 (8 pm) - December 17 (8 am), December 17 (8 pm) - December 18 (8 am), December 21 (8 pm) - December 22 (8 am), December 22 (8 pm) - December 23 (8 am)', 'community_heading': 'Tofield', 'facility_name': 'Tofield Healthcare Centre', 'program_or_service': 'Emergency Department', 'raw_block_text': 'Program or Service: Emergency Department | Bed or Space Reduction: No Physician on site due to recruitment. 12 hour VEP coverage only. November 25 (8 pm) - November 26 (8 am), November 26 (8 pm) - November 27 (8 am), November 30 (8 pm) - December 1 (8 am), December 1 (8 pm) - December 2 (8 am), December 2 (8 pm) - December 3 (8 am), December 3 (8 pm) - December 4 (8 am), December 7 (8 pm) - December 8 (8 am), December 8 (8 pm) - December 9 (8 am), December 9 (8 pm) - December 10 (8 am), December 10 (8 pm) - December 11 (8 am), December 14 (8 pm) - December 15 (8 am), December 15 (8 pm) - December 16 (8 am), December 16 (8 pm) - December 17 (8 am), December 17 (8 pm) - December 18 (8 am), December 21 (8 pm) - December 22 (8 am), December 22 (8 pm) - December 23 (8 am) | Reason: Due to clinical personnel shortage | Start Date: November 25, 2026 | Anticipated End Date: December 23, 2026', 'reason_text': 'Due to clinical personnel shortage', 'snapshot_url': 'https://www.albertahealthservices.ca/br/Page17594.aspx', 'start_date_text': 'November 25, 2026'}, '1': {'anticipated_end_date_text': 'November 11, 2026', 'bed_or_space_reduction_text': 'No coverage for Anesthetist services.', 'community_heading': 'Cold Lake', 'facility_name': 'Cold Lake Healthcare Centre (Rural Primary Stroke Centre)', 'program_or_service': 'Obstetrics - all services', 'raw_block_text': 'Program or Service: Obstetrics - all services | Bed or Space Reduction: No coverage for Anesthetist services. | Reason: Due to clinical personnel shortage | Start Date: November 10, 2026 | Anticipated End Date: November 11, 2026', 'reason_text': 'Due to clinical personnel shortage', 'snapshot_url': 'https://www.albertahealthservices.ca/br/Page17594.aspx', 'start_date_text': 'November 10, 2026'}, '3': {'anticipated_end_date_text': '', 'bed_or_space_reduction_text': 'No physician on site, nursing staff are present and Virtual Emergency Physician is supporting. November 18 (8 pm) - November 19 (8 am), November 19 (8 pm) - November 20 (8 am), November 20 (8 am - 8 pm), November 23 (8 pm) - November 24 (8 am), November 24 (8 pm) - November 25 (8 pm), November 28 (8 pm) - November 29 (8 am), November 30 (8 pm) - December 1 (8 am)', 'community_heading': 'Beaverlodge', 'facility_name': 'Beaverlodge Municipal Hospital', 'program_or_service': 'Emergency Department', 'raw_block_text': 'Program or Service: Emergency Department | Bed or Space Reduction: No physician on site, nursing staff are present and Virtual Emergency Physician is supporting. November 18 (8 pm) - November 19 (8 am), November 19 (8 pm) - November 20 (8 am), November 20 (8 am - 8 pm), November 23 (8 pm) - November 24 (8 am), November 24 (8 pm) - November 25 (8 pm), November 28 (8 pm) - November 29 (8 am), November 30 (8 pm) - December 1 (8 am) | Reason: Due to clinical personnel shortage | Start Date: November 17, 2026', 'reason_text': 'Due to clinical personnel shortage', 'snapshot_url': 'https://www.albertahealthservices.ca/br/Page17594.aspx', 'start_date_text': 'November 17, 2026'}, '7': {'anticipated_end_date_text': 'November 27, 2027', 'bed_or_space_reduction_text': 'No physician on-site starting early at 1900. Nursing staff to remain on site. November 27 (7 pm) - November 27 (9 pm)', 'community_heading': 'Boyle', 'facility_name': 'Boyle Healthcare Centre', 'program_or_service': 'Emergency Department', 'raw_block_text': 'Program or Service: Emergency Department | Bed or Space Reduction: No physician on-site starting early at 1900. Nursing staff to remain on site. November 27 (7 pm) - November 27 (9 pm) | Reason: Due to clinical personnel shortage | Start Date: November 27, 2026 | Anticipated End Date: November 27, 2027', 'reason_text': 'Due to clinical personnel shortage', 'snapshot_url': 'https://www.albertahealthservices.ca/br/Page17594.aspx', 'start_date_text': 'November 27, 2026'}, '10': {'anticipated_end_date_text': 'December 1, 2026', 'bed_or_space_reduction_text': 'No physician on-site, VEP and Locum program engaged. Nursing staff to remain on site. November 19 (9 am - 9 pm), November 24 (9 am) - November 25 (9 am), November 30 (9 am - 9 pm)', 'community_heading': 'Boyle', 'facility_name': 'Boyle Healthcare Centre', 'program_or_service': 'Emergency Department', 'raw_block_text': 'Program or Service: Emergency Department | Bed or Space Reduction: No physician on-site, VEP and Locum program engaged. Nursing staff to remain on site. November 19 (9 am - 9 pm), November 24 (9 am) - November 25 (9 am), November 30 (9 am - 9 pm) | Reason: Due to clinical personnel shortage | Start Date: November 17, 2026 | Anticipated End Date: December 1, 2026', 'reason_text': 'Due to clinical personnel shortage', 'snapshot_url': 'https://www.albertahealthservices.ca/br/Page17594.aspx', 'start_date_text': 'November 17, 2026'}, '14': {'anticipated_end_date_text': 'November 29, 2026', 'bed_or_space_reduction_text': 'Emergency Department open with Virtual Emergency Physician (VEP) coverage. Nursing staff remain on site. Stroke services are available during VEP coverage effective November 4, 2026. November 3 (9 pm) - November 4 (7 am), November 9 (9 pm) - November 10 (7 am), November 10 (3 pm) - November 11 (7 am), November 11 (9 pm) - November 12 (7 am), November 12 (3 pm) - November 13 (7 am), November 18 (9 pm) - November 19 (7 am), November 24 (7 pm) - November 25 (7 am), November 26 (11 pm) - November 27 (7 am), November 28 (9 pm) - November 29 (7 am)', 'community_heading': 'Hinton', 'facility_name': 'Hinton Healthcare Centre (Rural Primary Stroke Centre)', 'program_or_service': 'Emergency Department', 'raw_block_text': 'Program or Service: Emergency Department | Bed or Space Reduction: Emergency Department open with Virtual Emergency Physician (VEP) coverage. Nursing staff remain on site. Stroke services are available during VEP coverage effective November 4, 2026. November 3 (9 pm) - November 4 (7 am), November 9 (9 pm) - November 10 (7 am), November 10 (3 pm) - November 11 (7 am), November 11 (9 pm) - November 12 (7 am), November 12 (3 pm) - November 13 (7 am), November 18 (9 pm) - November 19 (7 am), November 24 (7 pm) - November 25 (7 am), November 26 (11 pm) - November 27 (7 am), November 28 (9 pm) - November 29 (7 am) | Reason: Due to clinical personnel shortage | Start Date: November 3, 2026 | Anticipated End Date: November 29, 2026', 'reason_text': 'Due to clinical personnel shortage', 'snapshot_url': 'https://www.albertahealthservices.ca/br/Page17594.aspx', 'start_date_text': 'November 3, 2026'}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template',type=Path,required=True)
    args=parser.parse_args()
    def offline(event,values):
        if event in {'socket.connect','socket.getaddrinfo','subprocess.Popen','os.system','urllib.Request'}:
            raise RuntimeError('Offline Live regression attempted external IO: '+event)
    sys.addaudithook(offline)
    import live_tool as m
    from live_source_capture import SourceCapture
    from current_card_guard import FIELDS, require_own_current_census
    checks=[]
    def reject(name,call):
        try:call()
        except (ValueError,RuntimeError):checks.append(name);return
        raise AssertionError('Expected refusal: '+name)
    url='https://www.albertahealthservices.ca/br/Page17594.aspx'
    def capture(text):
        def saved(_):
            return dict(content=text.encode(),final_url=url,http_status=200,fetched_at='2026-11-29T00:00:00+00:00')
        return SourceCapture(fetch_source=saved).get_html(url)
    for heading in ['AHS Facilities: Temporary Service Updates',
                    'AHS Facilities Temporary Bed / Space Reductions',
                    'AHS <span>Facilities</span> — Temporary Service Notices',
                    'AHS Facilities: Temporary Service Disruptions',
                    'AHS Facilities: Temporary Service Changes']:
        assert capture('<h1>'+heading+'</h1>')
    reject('wrong-page-heading',lambda:capture('<h1>Account sign in</h1>'))
    assert capture('<h1>AHS Facilities: Temporary Service Updates</h1><h1>AHS Facilities: Temporary Service Updates</h1><h1>Tofield</h1>')
    reject('ambiguous-heading',lambda:capture('<h1>AHS Facilities: Temporary Service Updates</h1><h1>AHS Facilities: Temporary Service Disruptions</h1>'))
    # AHS's captured December 4 markup has no colon and uses &nbsp;.
    publisher_capture=SourceCapture(fetch_source=lambda _: None)
    publisher_capture.source_text=['<p class="small"><strong>Last Updated</strong>&nbsp;December 4, 2026 (Updated Tuesdays and Fridays at 5 p.m.)</p>']
    assert publisher_capture.publisher_updated()=='2026-12-04'
    publisher_capture.source_text.append('<p><strong>Last Updated:</strong> December 1, 2026</p>')
    assert publisher_capture.publisher_updated()=='2026-12-04'
    publisher_capture.source_text=['<p>Last Updated:December 1, 2026</p>']
    assert publisher_capture.publisher_updated()=='2026-12-01'
    publisher_capture.source_text=['<p>Last Updated: February 30, 2026</p>']
    assert publisher_capture.publisher_updated() is None
    publisher_capture.source_text=['<p>Updated Tuesdays and Fridays at 5 p.m.</p>']
    assert publisher_capture.publisher_updated() is None
    row={k:v for k,v in ROWS['3'].items() if k!='raw_block_text'}
    def own_html(value,omit=()):
        return '<div class="modal" id="own"><div class="modal-header"><h4>'+escape(value['facility_name'])+'</h4></div><div class="modal-body">'+''.join('<p><strong>'+label+':</strong> '+escape(str(value.get(field) or ''))+'</p>' for label,field in FIELDS.items() if field not in omit)+'</div></div>'
    page=own_html(row,('anticipated_end_date_text',))
    result=require_own_current_census([row],[page])
    assert result['parsed_rows']==result['source_sections']==1
    assert result['omitted_optional_end_dates'][0]['value'] is None
    reject('missing-required-reason',lambda:require_own_current_census([row],[own_html(row,('reason_text','anticipated_end_date_text'))]))
    reject('missing-modal',lambda:require_own_current_census([row],['<p>Page incomplete</p>']))
    reject('unsupported-empty-layout-not-all-clear',lambda:require_own_current_census([],['<div>New unsupported layout</div>']))
    reject('changed-own-start',lambda:require_own_current_census([dict(row,start_date_text='November 17, 2027')],[page]))
    reject('duplicate-card',lambda:require_own_current_census([row],[page+page]))
    when=datetime.fromisoformat('2026-11-29T00:00:00+00:00')
    windows=m._schedule_windows(row['bed_or_space_reduction_text'],when,row)
    assert len(windows)==7 and all(start.year==2026 and stop.year==2026 for start,stop in windows)
    assert windows==m._schedule_windows(row['bed_or_space_reduction_text'],datetime.fromisoformat('2040-01-01T00:00:00+00:00'),row)
    military='No physician on-site starting early at 1900. '+row['bed_or_space_reduction_text']
    assert m._schedule_windows(military,when,dict(row,bed_or_space_reduction_text=military))==windows
    reject('genuine-two-year-ambiguity',lambda:m._runtime_windows(ROWS['7'],when))
    reject('true-explicit-year-conflict',lambda:m._schedule_windows(row['bed_or_space_reduction_text']+' next year',when,row))
    reject('unreceived-service',lambda:m._live_subject_scope(dict(ROWS['10'],bed_or_space_reduction_text='No physician on site. Oncology services unavailable.')))
    reject('support-role-wrong-programme',lambda:m._live_subject_scope(dict(ROWS['1'],program_or_service='Emergency Department')))
    for i in ('0','1','10','14'):
        assert m._live_subject_scope(ROWS[i])['disposition']=='own_posting'
    lookup,sites=m._site_lookup(m.public_constant(args.template.read_text(),'DATA'))
    assert all(m._resolve_site(ROWS[i],lookup,sites) for i in ('0','1','14'))
    unknown=dict(ROWS['0'],facility_name='Unregistered Example Hospital')
    assert m._resolve_site(unknown,lookup,sites) is None
    assert m._classify_row(unknown,when) in ('active_now','scheduled') and m._runtime_windows(unknown,when)
    print(json.dumps(dict(status='PASS',offline=True,Source_requests=0,public_writes=0,
                         own_missing_end_received_as_unknown=True,source_year_not_capture_year=True,
                         genuine_date_conflict_retained=True,exact_aliases=3,refusals=checks),sort_keys=True))

if __name__=='__main__':
    main()
