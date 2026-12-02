"""Illustrative aircraft capability classes; not aircraft performance or operating limits."""
PROFILES={
 'jetson':{'name':'Jetson ONE-inspired','label':'Jetson ONE','endurance':20,'speed':40,'reserve':25,'assessment':3,'base_requirement':'public reference'},
 'uas':{'name':'Multirotor UAV (illustrative)','label':'Multirotor UAV','endurance':45,'speed':40,'reserve':25,'assessment':5,'base_requirement':'public reference'},
 'vtol':{'name':'Fixed-wing VTOL UAV (illustrative)','label':'Fixed-wing VTOL UAV','endurance':100,'speed':80,'reserve':25,'assessment':10,'base_requirement':'public reference'},
 'helicopter':{'name':'Helicopter (illustrative)','label':'Helicopter','endurance':180,'speed':180,'reserve':25,'assessment':10,'base_requirement':'airport or other public reference'},
 'plane':{'name':'Fixed-wing airplane (illustrative)','label':'Fixed-wing airplane','endurance':180,'speed':180,'reserve':25,'assessment':10,'base_requirement':'airport reference only'},
}

def validate(raw):
    if not isinstance(raw,dict) or set(raw)!=set(PROFILES) or any(type(v) is not int or not 0<=v<=8 for v in raw.values()) or not sum(raw.values()):raise ValueError('Choose 0–8 aircraft per type, with at least one aircraft in the fleet.')
    return dict(raw)

def compatible(kind,site):
    # The reference category is only a coarse modeling restriction; runway,
    # helipad, surface and permissions are not verified by this app.
    return kind!='plane' or site.get('type')=='airport'
