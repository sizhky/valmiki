from valmiki.app import _split_padas


def test_split_at_space_nearest_midpoint():
    line = 'ఉక్తవాక్యే మునౌ తస్మిన్నుభౌ రాఘవలక్ష్మణౌ.'
    assert _split_padas(line) == ['ఉక్తవాక్యే మునౌ', 'తస్మిన్నుభౌ రాఘవలక్ష్మణౌ.']


def test_no_space_keeps_one_pada():
    assert _split_padas(' abc ') == ['abc']
