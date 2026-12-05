import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class BrowserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=subprocess.Popen(['python','-m','http.server','5189','--directory',str(ROOT/'web')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(40):
            try:
                urllib.request.urlopen('http://127.0.0.1:5189/').close(); return
            except OSError: time.sleep(.1)
        raise RuntimeError('server failed')

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate();cls.server.wait()

    def test_edit_save_resume_and_export(self):
        with sync_playwright() as p, tempfile.TemporaryDirectory() as directory:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            errors=[];page.on('pageerror',lambda error: errors.append(str(error)))
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':10,'text':'最初の字幕','speaker':'話者1'},{'start':10,'end':20,'text':'二番目の字幕','speaker':'話者1'}],'candidates':[{'start':0,'end':20,'title':'テスト候補','summary':'学園祭の企画を相談します。','summary_method':'extractive-v1','reasons':['時間帯の偏りを避けるため選出']}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            self.assertIn('学園祭の企画',page.locator('.candidate-summary').inner_text())
            page.get_by_text('この候補が選ばれた理由',exact=True).click()
            self.assertIn('時間帯の偏り',page.locator('.candidate li').inner_text())
            page.get_by_text('話者の名前をまとめて設定',exact=True).click()
            page.get_by_label('話者1の名前',exact=True).fill('司会')
            page.get_by_role('button',name='この話者をまとめて変更').click()
            self.assertEqual(page.locator('#segments input').nth(1).input_value(),'司会')
            page.locator('#search').fill('存在しない言葉')
            self.assertEqual(page.locator('.candidate').count(),0)
            page.locator('#search').fill('最初の字幕')
            self.assertEqual(page.locator('.candidate').count(),1)
            page.locator('#sort').select_option('time')
            page.get_by_role('button',name='この範囲を編集').click()
            self.assertIn('20.0秒',page.locator('#duration').inner_text())
            page.locator('#segments textarea').first.fill('修正した字幕')
            page.locator('#segments input').first.fill('話者A')
            page.locator('#title').fill('保存するタイトル')
            page.locator('#format').select_option('landscape')
            page.locator('#videoLayout').select_option('radio-purple')
            page.locator('#programName').fill('テスト番組')
            page.locator('#episodeDate').fill('2026-11-27')
            with page.expect_download() as event: page.locator('#saveSession').click()
            saved=Path(directory)/'session.json';event.value.save_as(saved)
            data=json.loads(saved.read_text())
            self.assertEqual(data['project']['segments'][0]['text'],'修正した字幕')
            page.reload()
            page.locator('#project').set_input_files(saved)
            self.assertEqual(page.locator('#segments textarea').first.input_value(),'修正した字幕')
            self.assertEqual(page.locator('#title').input_value(),'保存するタイトル')
            self.assertEqual(page.locator('#format').input_value(),'landscape')
            self.assertEqual(page.locator('#programName').input_value(),'テスト番組')
            self.assertEqual(page.locator('#episodeDate').input_value(),'2026-11-27')
            with page.expect_download() as event: page.locator('#download').click()
            clip=Path(directory)/'clip.json';event.value.save_as(clip)
            self.assertEqual(json.loads(clip.read_text())['segments'][0]['speaker'],'話者A')
            self.assertEqual(json.loads(clip.read_text())['layout']['preset'],'radio-purple')
            page.locator('#volume').fill('2')
            page.locator('#download').click()
            self.assertIn('BGM音量は',page.locator('#status').inner_text())
            page.on('dialog',lambda dialog: dialog.accept())
            page.locator('#clear').click()
            self.assertFalse(page.locator('#editor').is_visible())
            self.assertEqual(errors,[])
            browser.close()



    def test_boundary_subtitle_does_not_change_clip_start(self):
        with sync_playwright() as p,tempfile.TemporaryDirectory() as directory:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            page.goto('http://127.0.0.1:5189/')
            data=dict(version=1,audio_name='radio.mp3',segments=[dict(start=664.7,end=665.7,text='境界の字幕'),dict(start=665.7,end=710,text='次の字幕')],candidates=[dict(start=665,end=709,title='候補')])
            page.locator('#project').set_input_files(dict(name='analysis.json',mimeType='application/json',buffer=json.dumps(data).encode()))
            page.get_by_role('button',name='この範囲を編集',exact=True).click()
            self.assertEqual(page.locator('#start').input_value(),'665')
            self.assertIn('動画内の表示：0.0–0.7秒',page.locator('#segments small').first.inner_text())
            with page.expect_download() as event:page.locator('#download').click()
            target=Path(directory)/'edit.json';event.value.save_as(target)
            saved=json.loads(target.read_text())
            self.assertEqual(saved['start'],665)
            self.assertEqual(saved['segments'][0]['start'],664.7)
            page.on('dialog',lambda dialog:dialog.accept())
            browser.close()

    def test_speaker_icon_upload_resume_rename_and_remove(self):
        from PIL import Image
        from io import BytesIO
        icon=BytesIO();Image.new('RGB',(120,80),'#2477CC').save(icon,format='PNG')
        data=dict(version=1,audio_name='radio.mp3',segments=[dict(start=0,end=20,text='字幕',speaker='A'),dict(start=20,end=40,text='次',speaker='B')],candidates=[dict(start=0,end=40,title='候補')])
        with sync_playwright() as p,tempfile.TemporaryDirectory() as directory:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True);page.goto('http://127.0.0.1:5189/')
            page.locator('#project').set_input_files(dict(name='analysis.json',mimeType='application/json',buffer=json.dumps(data).encode()))
            page.locator('#iconA').set_input_files(dict(name='icon.png',mimeType='image/png',buffer=icon.getvalue()))
            page.locator('.pv-a img').wait_for()
            with page.expect_download() as event:page.locator('#saveSession').click()
            session=Path(directory)/'session.json';event.value.save_as(session)
            saved=json.loads(session.read_text())
            self.assertTrue(saved['project']['speaker_icons']['A'].startswith('data:image/png;base64,'))
            page.reload();page.locator('#project').set_input_files(session)
            page.locator('.pv-a img').wait_for()
            page.get_by_text('話者の名前をまとめて設定',exact=True).click()
            page.get_by_label('Aの名前',exact=True).fill('司会')
            page.get_by_role('button',name='この話者をまとめて変更').first.click()
            page.locator('.pv-a img').wait_for()
            with page.expect_download() as event:page.locator('#download').click()
            output=Path(directory)/'edit.json';event.value.save_as(output)
            self.assertIn('司会',json.loads(output.read_text())['layout']['speaker_icons'])
            page.locator('#removeIconA').click()
            self.assertEqual(page.locator('.pv-a img').count(),0)
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

    def test_playback_speed_keeps_source_clock_and_export(self):
        with sync_playwright() as p, tempfile.TemporaryDirectory() as directory:
            audio=Path(directory)/'radio.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=24',str(audio)],check=True)
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':4,'text':'字幕','speaker':'A'}],'candidates':[{'start':1,'end':3,'title':'候補'}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            page.locator('#audioFile').set_input_files(audio)
            page.wait_for_function('Number.isFinite(document.querySelector("#audio").duration)')
            page.evaluate('document.querySelector("#audio").currentTime=1')
            page.locator('#skipForward').click()
            self.assertAlmostEqual(page.locator('#audio').evaluate('(a)=>a.currentTime'),11,places=1)
            page.locator('#skipBack').click()
            page.locator('#skipBack').click()
            self.assertAlmostEqual(page.locator('#audio').evaluate('(a)=>a.currentTime'),0,places=1)
            self.assertTrue(page.locator('#audio').evaluate('(a)=>a.paused'))
            page.evaluate('document.querySelector("#audio").currentTime=1')
            page.locator('#playbackSpeed').select_option('2')
            self.assertEqual(page.locator('#audio').evaluate('(a)=>a.playbackRate'),2)
            self.assertAlmostEqual(page.locator('#audio').evaluate('(a)=>a.currentTime'),1,places=1)
            page.locator('#playbackSpeed').select_option('0.5')
            page.locator('#audioFile').set_input_files(audio)
            page.wait_for_function('Number.isFinite(document.querySelector("#audio").duration)')
            self.assertEqual(page.locator('#audio').evaluate('(a)=>a.playbackRate'),.5)
            with page.expect_download() as event:page.locator('#download').click()
            target=Path(directory)/'edit.json';event.value.save_as(target)
            edit=json.loads(target.read_text());self.assertEqual((edit['start'],edit['end']),(1,3))
            for width in [1280,390]:
                page.set_viewport_size({'width':width,'height':800})
                box=page.locator('#playbackSpeed').bounding_box()
                self.assertLessEqual(box['y']+box['height'],800)
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

    def test_laughter_review_and_delete(self):
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page()
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':4,'text':'会話','speaker':'A'},{'start':1,'end':3,'text':'(笑い声)','speaker':'','event':'laughter','needs_review':True}],'candidates':[{'start':0,'end':4,'title':'候補'}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            self.assertIn('要確認',page.locator('.laughter-notice').inner_text())
            self.assertNotIn('話者',page.locator('#speakerA').inner_text())
            page.get_by_role('button',name='笑い声を確認済みにする').click()
            self.assertIn('確認済み',page.locator('.laughter-notice').inner_text())
            page.get_by_role('button',name='この笑い声字幕を削除').click()
            self.assertEqual(page.locator('.laughter-notice').count(),0)
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

    def test_bgm_choice_preview_save_resume(self):
        with sync_playwright() as p, tempfile.TemporaryDirectory() as directory:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':4,'text':'会話','speaker':'A'}],'candidates':[{'start':0,'end':4,'title':'候補'}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            page.locator('#bgmChoice').select_option('cafe')
            page.wait_for_function('Number.isFinite(document.querySelector("#bgmPreview").duration)')
            with page.expect_download() as event:page.locator('#saveSession').click()
            target=Path(directory)/'session.json';event.value.save_as(target)
            self.assertEqual(json.loads(target.read_text())['selection']['bgm'],{'mode':'builtin','id':'cafe'})
            page.reload();page.locator('#project').set_input_files(target)
            self.assertEqual(page.locator('#bgmChoice').input_value(),'cafe')
            page.locator('#bgmChoice').select_option('none')
            self.assertTrue(page.locator('#bgmPreview').is_hidden())
            page.locator('#bgmChoice').select_option('custom')
            page.locator('#customBgmFile').set_input_files(ROOT/'web/bgm/pop.mp3')
            page.wait_for_function('Number.isFinite(document.querySelector("#bgmPreview").duration)')
            with page.expect_download() as event:page.locator('#download').click()
            target=Path(directory)/'edit.json';event.value.save_as(target)
            self.assertEqual(json.loads(target.read_text())['bgm'],{'mode':'custom','filename':'pop.mp3'})
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

    def test_timeline_seek_and_marker_resume(self):
        with sync_playwright() as p, tempfile.TemporaryDirectory() as directory:
            audio=Path(directory)/'radio.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=24',str(audio)],check=True)
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':24,'text':'会話','speaker':'A'},{'start':8,'end':10,'text':'(笑い声)','speaker':'','event':'laughter'}],'candidates':[{'start':3,'end':20,'title':'候補'}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            self.assertEqual(page.locator('.point-laughter').count(),1)
            self.assertTrue(page.locator('#addMarker').is_disabled())
            page.locator('#audioFile').set_input_files(audio)
            page.wait_for_function('Number.isFinite(document.querySelector("#audio").duration)')
            page.locator('.point-laughter').click()
            self.assertAlmostEqual(page.locator('#audio').evaluate('(a)=>a.currentTime'),8,places=1)
            page.locator('#addMarker').click()
            self.assertEqual(page.locator('.point-note').count(),1)
            page.locator('#markerList').evaluate('(e)=>e.closest("details").open=true')
            page.locator('#markerList input').fill('ここで効果音')
            with page.expect_download() as event:page.locator('#saveSession').click()
            target=Path(directory)/'session.json';event.value.save_as(target)
            self.assertEqual(json.loads(target.read_text())['project']['markers'],[{'time':8,'label':'ここで効果音'}])
            page.reload();page.locator('#project').set_input_files(target)
            self.assertEqual(page.locator('.point-note').count(),1)
            page.locator('#markerList').evaluate('(e)=>e.closest("details").open=true')
            page.get_by_role('button',name='0:08.0の編集メモを削除').click()
            self.assertEqual(page.locator('.point-note').count(),0)
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

    def test_soundboard_places_edits_saves_and_removes_effect(self):
        with sync_playwright() as p, tempfile.TemporaryDirectory() as directory:
            audio=Path(directory)/'radio.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=4',str(audio)],check=True)
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':4,'text':'会話','speaker':'A'}],'candidates':[{'start':0,'end':4,'title':'候補'}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            page.locator('#audioFile').set_input_files(audio)
            page.wait_for_function('Number.isFinite(document.querySelector("#audio").duration)')
            page.evaluate('document.querySelector("#audio").currentTime=1.5')
            page.locator('[data-sfx="ping"]').click()
            self.assertEqual(page.locator('.point-sfx').count(),1)
            page.locator('#sfxList').evaluate('(e)=>e.closest("details").open=true')
            time=page.locator('.sfx-event input').first;time.fill('2');time.dispatch_event('change')
            with page.expect_download() as event:page.locator('#saveSession').click()
            target=Path(directory)/'session.json';event.value.save_as(target)
            self.assertEqual(json.loads(target.read_text())['selection']['sfx'],[{'id':'ping','time':2,'volume':.6}])
            page.reload();page.locator('#project').set_input_files(target)
            self.assertEqual(page.locator('.point-sfx').count(),1)
            page.locator('#audioFile').set_input_files(audio)
            page.wait_for_function('Number.isFinite(document.querySelector("#audio").duration)')
            page.evaluate('window.effectCount=0;window.NativeAudio=window.Audio;window.Audio=function(src){window.effectCount++;return new window.NativeAudio(src)}')
            page.locator('#audio').evaluate('(a)=>{a.currentTime=1.8}')
            page.locator('#audio').evaluate('(a)=>a.play()')
            page.wait_for_function('window.effectCount===1')
            page.locator('#audio').evaluate('(a)=>a.pause()')
            self.assertEqual(page.locator('.point-sfx').count(),1)
            page.locator('#recordSfx').uncheck();page.locator('[data-sfx="pop"]').click()
            self.assertEqual(page.locator('.point-sfx').count(),1)
            page.locator('#sfxList').evaluate('(e)=>e.closest("details").open=true')
            page.get_by_role('button',name='効果音を削除',exact=True).click()
            self.assertEqual(page.locator('.point-sfx').count(),0)
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

    def test_speaker_review_filter_confirm_save_and_recheck(self):
        with sync_playwright() as p, tempfile.TemporaryDirectory() as directory:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':2,'text':'曖昧な発話','speaker':'A','speaker_review':{'needs_review':True,'reasons':['発話が短い']}},{'start':2,'end':4,'text':'別の発話','speaker':'B','speaker_review':{'needs_review':False,'reasons':[]}}],'candidates':[{'start':0,'end':4,'title':'候補'}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            self.assertEqual(page.locator('.needs-review').count(),1)
            page.locator('#onlySpeakerReview').check()
            self.assertEqual(page.locator('.segment').count(),1)
            page.get_by_role('button',name='話者を確認済みにする',exact=True).click()
            self.assertEqual(page.locator('.segment').count(),0)
            page.locator('#onlySpeakerReview').uncheck()
            with page.expect_download() as event:page.locator('#saveSession').click()
            target=Path(directory)/'session.json';event.value.save_as(target)
            self.assertTrue(json.loads(target.read_text())['project']['segments'][0]['speaker_confirmed'])
            page.reload();page.locator('#project').set_input_files(target)
            self.assertEqual(page.locator('.needs-review').count(),0)
            page.get_by_role('button',name='話者を再確認に戻す').click()
            self.assertEqual(page.locator('.needs-review').count(),1)
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

    def test_custom_layout_numeric_drag_save_and_reset(self):
        with sync_playwright() as p, tempfile.TemporaryDirectory() as directory:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(accept_downloads=True)
            page.goto('http://127.0.0.1:5189/')
            project={'version':1,'audio_name':'radio.wav','segments':[{'start':0,'end':4,'text':'会話','speaker':'A'}],'candidates':[{'start':0,'end':4,'title':'候補'}]}
            page.locator('#project').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
            page.locator('#layoutControls').evaluate('(e)=>e.open=true')
            page.locator('#layoutPart').select_option('subtitleA')
            page.locator('#layoutY').fill('5');page.locator('#layoutY').dispatch_event('change')
            self.assertIn('px',page.locator('.pv-ba').evaluate('(e)=>e.style.translate'))
            page.locator('#videoPreview').scroll_into_view_if_needed()
            box=page.locator('.pv-title').bounding_box()
            page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
            page.mouse.down();page.mouse.move(box['x']+box['width']/2+10,box['y']+box['height']/2+10,steps=3);page.mouse.up()
            with page.expect_download() as event:page.locator('#saveSession').click()
            target=Path(directory)/'session.json';event.value.save_as(target)
            offsets=json.loads(target.read_text())['selection']['layout']['offsets']
            self.assertAlmostEqual(offsets['subtitleA']['y'],.05)
            self.assertGreater(offsets['title']['x'],0)
            page.reload();page.locator('#project').set_input_files(target)
            page.locator('#layoutControls').evaluate('(e)=>e.open=true')
            page.locator('#layoutPart').select_option('subtitleA')
            self.assertEqual(page.locator('#layoutY').input_value(),'5')
            page.locator('#resetLayout').click()
            self.assertEqual(page.locator('#layoutY').input_value(),'0')
            page.on('dialog',lambda dialog:dialog.accept());browser.close()

if __name__=='__main__': unittest.main()
