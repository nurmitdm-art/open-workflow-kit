import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from health_workflow import (Observation, Workout, select_observations, reconcile_workouts,
    personal_reference, allowed_summary, movement_context, demo)

NOW = datetime(2030, 1, 15, 12, tzinfo=timezone.utc)
DAY = NOW.date()
A = Observation('steps', DAY, 1000, 'count', 'a', NOW-timedelta(minutes=2), NOW, 'day_so_far')
B = replace(A, value=1400, source='b')
PREF = {'steps': ('a','b'), 'pulse': ('a',), 'hrv_ms': ('a','b')}

def select(*rows):
    return select_observations(rows,NOW,PREF)

class HealthWorkflowTests(unittest.TestCase):
    def test_overlap_never_sums(self):
        self.assertEqual(select(A,B)[(DAY,'steps')],A)
    def test_explicit_fallback(self):
        self.assertEqual(select(replace(A,coverage='partial_response'),B)[(DAY,'steps')],B)
    def test_unknown_source_not_allowed(self):
        self.assertEqual(select(replace(A,source='unknown')), {})
    def test_missing_is_not_zero(self):
        self.assertNotIn((DAY,'steps'),select())
        self.assertEqual(select(replace(A,value=0))[(DAY,'steps')].value,0)
    def test_invalid_units_and_nan(self):
        self.assertEqual(select(replace(A,unit='km'),replace(A,value=float('nan'))),{})
    def test_bool_is_not_numeric(self):
        self.assertEqual(select(replace(A,value=True)),{})
    def test_future_or_invalid_timing(self):
        self.assertEqual(select(replace(A,observed_at=NOW+timedelta(seconds=1)),replace(A,fetched_at=NOW+timedelta(seconds=1))),{})
    def test_mismatched_day(self):
        self.assertEqual(select(replace(A,day=DAY-timedelta(days=1))),{})
    def test_past_partial_day_not_full(self):
        past=NOW-timedelta(days=1)
        self.assertEqual(select(replace(A,day=past.date(),observed_at=past,fetched_at=NOW)),{})
    def test_stale_today_fallback(self):
        self.assertEqual(select(replace(A,observed_at=NOW-timedelta(hours=3),fetched_at=NOW-timedelta(hours=2)),B)[(DAY,'steps')],B)
    def test_stale_pulse_not_current(self):
        o=replace(A,metric='pulse',unit='bpm',value=75,observed_at=NOW-timedelta(hours=2))
        self.assertEqual(select(o),{})
    def test_conflicting_same_source_rejected(self):
        self.assertEqual(select(A,replace(A,value=1800),B)[(DAY,'steps')],B)
    def test_duplicate_repeat_is_idempotent(self):
        self.assertEqual(select(A,A,B),select(A,B))
    def test_retention(self):
        old=NOW-timedelta(days=30);x=replace(A,day=old.date(),observed_at=old,fetched_at=old,coverage='complete')
        self.assertEqual(select(x),{})
    def test_reference_does_not_mix_sources(self):
        rows=[]
        for i in range(1,4):
            old=NOW-timedelta(days=i)
            rows.append(replace(A,metric='hrv_ms',unit='ms',value=40+i,source='a' if i<3 else 'b',day=old.date(),observed_at=old,fetched_at=old,coverage='complete'))
        r=personal_reference(select(*rows),'hrv_ms','a',DAY)
        self.assertEqual(r['count'],2);self.assertEqual(r['state'],'collecting');self.assertIsNone(r['median']);self.assertEqual(r['remaining_to_first_reference'],1)
    def test_provisional_reference(self):
        self.assertEqual(demo()['reference']['state'],'provisional')
        self.assertEqual(demo()['reference']['median'],50)
    def test_workout_match(self):
        start=NOW-timedelta(hours=1);end=start+timedelta(minutes=30)
        first=Workout('a','walk',start,end,2.1);second=Workout('b','walk',start+timedelta(minutes=1),end+timedelta(minutes=1),2.3)
        x,n=reconcile_workouts([second,first],NOW,('a','b'))
        self.assertEqual(x,[first]);self.assertEqual(n,1)
    def test_workouts_nonoverlap_retained(self):
        start=NOW-timedelta(hours=3);end=start+timedelta(minutes=30)
        x,n=reconcile_workouts([Workout('a','walk',start,end),Workout('b','run',end+timedelta(minutes=30),end+timedelta(hours=1))],NOW,('a','b'))
        self.assertEqual(len(x),2);self.assertEqual(n,0)
    def test_scope_and_no_raw_timestamps(self):
        o=replace(A,metric='pulse',unit='bpm',value=75)
        r=allowed_summary(select(A,o),DAY)
        self.assertEqual(set(r['metrics']),{'steps'});self.assertEqual(set(r['metrics']['steps']),{'value','unit','source','coverage'})
        self.assertEqual(allowed_summary(select(A,o),DAY,frozenset())['metrics'],{})
    def test_malformed_runtime_types(self):
        self.assertEqual(select(replace(A,metric=[]),replace(A,day=NOW)),{})
    def test_adjacent_short_workouts_not_duplicates(self):
        start=NOW-timedelta(minutes=10);end=start+timedelta(minutes=2)
        x,n=reconcile_workouts([Workout('a','walk',start,end),Workout('b','walk',end,end+timedelta(minutes=2))],NOW,('a','b'))
        self.assertEqual(len(x),2);self.assertEqual(n,0)
    def test_invalid_export_policy(self):
        with self.assertRaises(ValueError):allowed_summary(select(A),DAY,frozenset({'unknown'}))
    def test_action_missing_and_goal(self):
        self.assertIn('No conclusion',movement_context({},DAY,1000));self.assertIn('no goal',movement_context(select(A),DAY));self.assertIn('reached',movement_context(select(A),DAY,1000))
    def test_demo_fictional(self):
        r=demo();self.assertTrue(r['fictional']);self.assertEqual(r['selected_steps'],3200);self.assertEqual(r['workouts_retained'],1)
        self.assertNotIn('pulse',r['approved_summary_example']['metrics'])

if __name__ == '__main__':unittest.main()
