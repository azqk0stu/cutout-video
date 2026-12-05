import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validateProject,exportEdit} from '../web/model.js';
const p={version:1,audio_name:'radio.mp3',segments:[{start:0,end:10,text:'こんにちは'},{start:10,end:20,text:'次の話題'}],candidates:[{start:0,end:20}]};
test('解析結果を受け取り、選択範囲に重なる字幕を元時刻のまま出力',()=>{validateProject(p);const e=exportEdit(p,11,18,p.segments,.12,'vertical');assert.equal(e.audio_name,'radio.mp3');assert.deepEqual(e.segments,[p.segments[1]]);assert.equal(e.start,11)});
test('不正な字幕時刻と逆転した編集範囲を拒否',()=>{assert.throws(()=>validateProject({...p,segments:[{start:10,end:0,text:'x'}]}));assert.throws(()=>exportEdit(p,20,10,p.segments,.12,'vertical'));assert.throws(()=>exportEdit(p,30,40,p.segments,.12,'vertical'))});
test('空の解析結果・不正なBGM音量・未対応サイズを拒否',()=>{
 assert.throws(()=>validateProject({...p,segments:[]}));
 assert.throws(()=>exportEdit(p,0,10,p.segments,2,'vertical'));
 assert.throws(()=>exportEdit(p,0,10,p.segments,.12,'unknown'));
});

test('他ソフト用字幕は選択開始を0秒にそろえ同時発話を残す', async()=>{
 const {exportSubtitles}=await import('../web/model.js');
 const edit={start:100,end:103,segments:[{start:99,end:102,text:'こんにちは',speaker:'A'},{start:101,end:104,text:'はい',speaker:'B'}]};
 const text=exportSubtitles(edit);
 assert.match(text,/00:00:00,000 --> 00:00:01,000/);
 assert.match(text,/00:00:01,000 --> 00:00:02,000\nA: こんにちは\nB: はい/);
 assert.match(text,/00:00:02,000 --> 00:00:03,000/);
 assert.ok(exportSubtitles(edit,'vtt').startsWith('WEBVTT\n'));
});

test('効果音の開始前からの余韻を保持し範囲外を除外する',()=>{
 const project={audio_name:'radio.wav',sfx:[{id:'ping',time:9.8,volume:.6},{id:'pop',time:1,volume:.6},{id:'drum',time:12,volume:.6}]};
 const output=exportEdit(project,10,12,[{start:10,end:12,text:'字幕'}],.12,'vertical');
 assert.deepEqual(output.sfx,[project.sfx[0]]);
 assert.throws(()=>exportEdit({...project,sfx:[{id:'ping',time:10,volume:2}]},10,12,[{start:10,end:12,text:'字幕'}],.12,'vertical'));
});
