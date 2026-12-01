"""Retrospective exercise, not an inventory of verified incident locations."""
MILTON = {
    'id': 'milton_lee', 'title': 'Hurricane Milton / Lee County', 'date': '2024-10-09',
    'summary': 'Milton caused coastal storm-surge flooding in Lee County and tornado damage in the Fort Myers area. This exercise samples broad coastal and mainland areas; priorities and individual check locations are illustrative, not observed damage records.',
    'sources': [
        {'title':'NOAA Storm Events Database — Hurricane Milton','url':'https://www.ncei.noaa.gov/access/storm-events-database/event-details/1223910'},
        {'title':'Lee County — Milton and Helene recovery archive','url':'https://www.leefl.gov/1049/Milton-Helene'},
        {'title':'City of Sanibel — beach park recovery','url':'https://www.mysanibel.com/295/Sanibel-Island-Beach-Park-Closures'},
    ],
    'points': [
        {'lat':26.455,'lon':-82.145,'label':'Western Sanibel area','priority':'red'},
        {'lat':26.45,'lon':-82.11,'label':'Central Sanibel area','priority':'red'},
        {'lat':26.44,'lon':-82.06,'label':'Eastern Sanibel area','priority':'yellow'},
        {'lat':26.46,'lon':-81.96,'label':'Coastal mainland area','priority':'yellow'},
        {'lat':26.452,'lon':-81.936,'label':'Northern Fort Myers Beach area','priority':'red'},
        {'lat':26.43,'lon':-81.916,'label':'Central Fort Myers Beach area','priority':'red'},
        {'lat':26.64,'lon':-81.87,'label':'Fort Myers mainland area','priority':'green'},
    ],
}
