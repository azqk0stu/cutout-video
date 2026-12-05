export function validateProject(p) {
  if (typeof p?.audio_name !== 'string' || !p.audio_name || !p.segments?.length) throw Error('元音声名と字幕が必要です');
  if (p?.version !== 1 || !Array.isArray(p.segments) || !Array.isArray(p.candidates)) throw Error('対応する解析結果ではありません');
  for (const s of p.segments) if (!Number.isFinite(s.start) || !Number.isFinite(s.end) || s.start < 0 || s.end <= s.start || typeof s.text !== 'string') throw Error('字幕の時刻・内容が不正です');
  for (const c of p.candidates) if (!Number.isFinite(c.start) || !Number.isFinite(c.end) || c.start < 0 || c.end <= c.start) throw Error('候補の時刻が不正です');
  if(p.markers!==undefined&&(!Array.isArray(p.markers)||p.markers.some(m=>!Number.isFinite(m.time)||m.time<0||typeof m.label!=='string')))throw Error('編集メモの形式が不正です');
  validateSfx(p.sfx||[]);
  return p;
}
export function validateSfx(events){
 const lengths={ping:.8,pop:.35,drum:.65};
 if(!Array.isArray(events)||events.length>500||events.some(e=>!Object.hasOwn(lengths,e.id)||!Number.isFinite(e.time)||e.time<0||!Number.isFinite(e.volume)||e.volume<0||e.volume>1))throw Error('効果音の時刻・種類・音量を確認してください（500件まで）');
 return events;
}
export function exportEdit(project, start, end, segments, bgmVolume, format) {
  if (!['vertical','square','landscape'].includes(format)) throw Error('動画サイズが不正です');
  if (!Number.isFinite(bgmVolume) || bgmVolume < 0 || bgmVolume > 1) throw Error('BGM音量は0〜1にしてください');
  if (!Number.isFinite(start) || !Number.isFinite(end) || start < 0 || end <= start) throw Error('終了時刻は開始時刻より後にしてください');
  if (!segments.some(s => s.end > start && s.start < end)) throw Error('字幕のある範囲を選んでください');
  const effects=validateSfx(project.sfx||[]).filter(e=>e.time<end&&e.time+({ping:.8,pop:.35,drum:.65}[e.id])>start);
  return {sfx:effects,version:1, audio_name:project.audio_name, start,end,segments:segments.filter(s=>s.end>start&&s.start<end),bgm_volume:bgmVolume,format};
}

export function exportSubtitles(edit, kind='srt') {
  if(!['srt','vtt'].includes(kind))throw Error('字幕形式が不正です');
  const cues=edit.segments.map(s=>({start:Math.max(0,Math.round((Math.max(s.start,edit.start)-edit.start)*1000)),end:Math.round((Math.min(s.end,edit.end)-edit.start)*1000),text:(s.speaker?`${s.speaker}: `:'')+s.text.trim()})).filter(s=>s.end>s.start&&s.text.trim()).sort((a,b)=>a.start-b.start||a.end-b.end);
  // Split overlapping turns into shared cues so editors do not hide one speaker.
  const boundaries=[...new Set(cues.flatMap(s=>[s.start,s.end]))].sort((a,b)=>a-b);
  const blocks=[];
  for(let i=0;i<boundaries.length-1;i++){
    const start=boundaries[i],end=boundaries[i+1];
    const text=cues.filter(s=>s.start<end&&s.end>start).map(s=>s.text).join('\n');
    if(!text)continue;
    const last=blocks.at(-1);
    if(last&&last.end===start&&last.text===text)last.end=end;
    else blocks.push({start,end,text});
  }
  function stamp(ms){const h=Math.floor(ms/3600000),m=Math.floor(ms/60000)%60,s=Math.floor(ms/1000)%60;return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}${kind==='srt'?',':'.'}${String(ms%1000).padStart(3,'0')}`}
  return (kind==='vtt'?'WEBVTT\n\n':'')+blocks.map((s,i)=>`${i+1}\n${stamp(s.start)} --> ${stamp(s.end)}\n${s.text.replace(/\r/g,'').replace(/\n\s*\n/g,'\n')}\n`).join('\n');
}
