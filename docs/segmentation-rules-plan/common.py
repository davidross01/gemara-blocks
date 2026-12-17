import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CORE = {'memra':'memra','mishnah':'mishnah_baraita','baraita':'mishnah_baraita',"ma'aseh":'maaseh','probe':'probe','kushya':'kushya','terutz':'terutz',
 'okimta':'terutz','pashat':'terutz','dchiya':'dchiya',"re'aya":'reaya','derasha':'reaya','hava amina':'hava_amina','diyuk':'diyuk','chiddush':'chiddush',
 'ela-pivot':'ela_pivot','shma minah':'shma_minah',"ba'aya":'baaya','teiku':'teiku','kashya':'kashya','teyuvta':'teyuvta','aside':'aside','mnemonic':'mnemonic','maskana':'maskana'}
def same(ai_core, app_mt):
    if ai_core == app_mt: return True
    if ai_core == 'shma_minah' and app_mt == 'maskana': return True
    return False
