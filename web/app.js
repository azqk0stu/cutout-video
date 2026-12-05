import {validateProject,exportEdit,exportSubtitles} from './model.js';
const $=id=>document.getElementById(id);
let project,url,stopAt,dirty=false;
let bgmUrl=null,customBgmName='',layoutOffsets={};
const SFX_LENGTHS={ping:.8,pop:.35,drum:.65},SFX_NAMES={ping:'キラッ',pop:'ポン',drum:'ドン'};
const activeSfx=new Set();let lastSfxTime=0,sfxFrame=null,playedSfx=new WeakSet();
function status(message){$('status').textContent=message}
function changed(){renderTimeline();dirty=true;$('saveState').textContent='未保存の変更があります'}
function range(start,end){$('start').value=start;$('end').value=end;renderSegments();updateDuration()}
function renderSegments(){
  const root=$('segments');root.replaceChildren();
  const inRange=project.segments.filter(s=>!s.event&&s.end>+$('start').value&&s.start<+$('end').value);
  $('speakerReviewCount').textContent=`この範囲の話者：要確認 ${inRange.filter(needsSpeakerReview).length}件 ／ 試聴確認済み ${inRange.filter(s=>s.speaker_confirmed).length}件。サインがなくても正解を保証しません。`;
  for(const s of project.segments){
    if($('onlySpeakerReview').checked&&!needsSpeakerReview(s))continue;
    if(s.end<=+$('start').value||s.start>=+$('end').value)continue;
    const box=document.createElement('div');box.className='segment';
    const clipStart=+$('start').value,clipEnd=+$('end').value;
    const visibleStart=Math.max(s.start,clipStart),visibleEnd=Math.min(s.end,clipEnd);
    const time=document.createElement('small');
    time.textContent=`元音声の字幕区間：${s.start.toFixed(1)}–${s.end.toFixed(1)}秒 ／ 動画内の表示：${(visibleStart-clipStart).toFixed(1)}–${(visibleEnd-clipStart).toFixed(1)}秒`;
    if(visibleStart!==s.start||visibleEnd!==s.end)time.textContent+='（切り抜き境界で字幕を切り詰めます）';
    const speaker=document.createElement('input');speaker.placeholder='話者名（任意）';speaker.setAttribute('aria-label','話者名');speaker.value=s.speaker||'';
    speaker.oninput=()=>{s.speaker=speaker.value;s.speaker_confirmed=false;s.speaker_review_requested=true;changed()};speaker.onchange=()=>{renderLayoutSpeakers();renderVideoPreview();renderSegments()};
    const text=document.createElement('textarea');text.setAttribute('aria-label',`${s.start.toFixed(1)}秒の字幕`);text.value=s.text;
    text.oninput=()=>{s.text=text.value;changed();renderVideoPreview()};box.append(time,speaker,text);
    if(!s.event){
      const review=document.createElement('div');review.className='speaker-review';
      const badge=document.createElement('strong');badge.className=needsSpeakerReview(s)?'review-badge needs-review':'review-badge';badge.textContent=s.speaker_confirmed?'話者・確認済み':needsSpeakerReview(s)?'話者・要確認':'話者・自動判定（未確認）';
      const reason=document.createElement('p');reason.textContent=s.speaker_confirmed?'試聴して確認済みにしました。':s.speaker_review?.reasons?.length?s.speaker_review.reasons.join(' ／ '):!s.speaker_review?'判定の詳しい情報がないため、試聴して確認してください。':'声の特徴に大きな曖昧さは見つかりませんでした。正解率を示すものではありません。';
      const preview=document.createElement('button');preview.type='button';preview.className='secondary';preview.textContent='この字幕の前後を試聴';preview.onclick=async()=>{const audio=$('audio');if(!audio.src||!Number.isFinite(audio.duration)){status('元音声を選択してください');return}stopAt=Math.min(audio.duration,s.end+1);audio.currentTime=Math.max(0,s.start-1);try{await audio.play()}catch(error){status(error.message)}};
      const confirm=document.createElement('button');confirm.type='button';confirm.className='secondary';confirm.textContent=s.speaker_confirmed?'話者を再確認に戻す':'話者を確認済みにする';confirm.onclick=()=>{if(!s.speaker?.trim()){status('話者名を入力してから確認してください');return}s.speaker_confirmed=!s.speaker_confirmed;s.speaker_review_requested=!s.speaker_confirmed;changed();renderSegments()};
      review.append(badge,reason,preview,confirm);box.prepend(review);
    }
    if(s.event==='laughter'){
      speaker.hidden=true;
      const notice=document.createElement('p');notice.textContent=s.needs_review?'笑い声の検出候補・要確認（話者は未判定）':'笑い声・確認済み';notice.className='laughter-notice';box.prepend(notice);
      const row=document.createElement('div');row.className='row';
      for(const key of ['start','end']){
        const label=document.createElement('label');label.textContent=key==='start'?'笑い声の開始（秒）':'笑い声の終了（秒）';
        const input=document.createElement('input');input.type='number';input.min='0';input.step='0.1';input.value=s[key];
        input.onchange=()=>{const value=Number(input.value);if(!Number.isFinite(value)||value<0||(key==='start'?value>=s.end:value<=s.start)){input.value=s[key];status('笑い声の開始・終了時刻を確認してください');return}s[key]=value;changed();renderSegments()};label.append(input);row.append(label);
      }
      const confirm=document.createElement('button');confirm.className='secondary';confirm.textContent='笑い声を確認済みにする';confirm.onclick=()=>{s.needs_review=false;changed();renderSegments()};
      const remove=document.createElement('button');remove.className='secondary';remove.textContent='この笑い声字幕を削除';remove.onclick=()=>{project.segments=project.segments.filter(item=>item!==s);changed();renderSegments();renderVideoPreview()};box.append(row,confirm,remove);
    }
    root.append(box);
  }
}
function loadProject(p,selection){
  project=validateProject(p);project.markers=project.markers||[];project.sfx=project.sfx||[];stopSfx();renderMarkerList();renderSfxList();project.speaker_icons=Object.assign(Object.create(null),p.speaker_icons||{},selection?.layout?.speaker_icons||{});$('editor').hidden=false;
  renderCandidates();renderSpeakers();
  const c=selection||project.candidates[0]||{start:project.segments[0].start,end:Math.min(project.segments.at(-1).end,project.segments[0].start+60)};
  range(c.start,c.end);$('title').value=c.title||'';$('volume').value=c.bgm_volume??0.12;$('format').value=c.format||'vertical';
  const bgm=c.bgm;customBgmName=bgm?.filename||'';$('customBgmFile').value='';
  if(bgmUrl)URL.revokeObjectURL(bgmUrl);bgmUrl=null;
  $('bgmChoice').value=bgm?.mode==='builtin'?bgm.id:(bgm?.mode==='custom'||(!bgm&&selection)?'custom':'none');
  if(!$('bgmChoice').value)$('bgmChoice').value='none';updateBgmPreview();
  const layout=c.layout||{};layoutOffsets=readLayoutOffsets(layout.offsets||{});syncLayoutInputs();
  $('videoLayout').value=layout.preset||'radio-pop';$('programName').value=layout.program_name||'';$('episodeDate').value=layout.episode_date||'';
  renderLayoutSpeakers(layout.speaker_order);renderVideoPreview();
  dirty=false;$('saveState').textContent='読み込み済み';
  $('analysisInfo').textContent=project.analysis?.test_seconds ? `冒頭${project.analysis.test_seconds}秒の解析です。全編ではありません。` : (project.analysis?.test_seconds===0 ? '全編を解析したデータです。' : '解析範囲は不明です。');
}
$('project').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  if(dirty&&!confirm('未保存の編集があります。新しいデータを読み込みますか？'))return;
  try{
    const data=JSON.parse(await file.text());
    if(data.kind==='campus-voice-session'){
      validateProject(data.project);
      exportEdit(data.project,data.selection.start,data.selection.end,data.project.segments,data.selection.bgm_volume,data.selection.format);
      loadProject(data.project,data.selection);
    }else loadProject(data);
    status('読み込みました。試聴するには元音声を選択してください。');
  }catch(e){status(e.message)}
};
$('audioFile').onchange=e=>{
  const file=e.target.files[0];if(!file)return;
  if(project&&file.name!==project.audio_name){status(`元音声は「${project.audio_name}」を選んでください。`);e.target.value='';return}
  $('audio').pause();stopAt=null;if(url)URL.revokeObjectURL(url);
  url=URL.createObjectURL(file);$('audio').src=url;$('playingFile').textContent=file.name;status('音声を読み込みました。候補の前後を確認してください。');
};
for(const id of ['start','end'])$(id).onchange=()=>{renderSegments();updateDuration();changed()};
for(const id of ['title','volume','format','videoLayout','programName','episodeDate','speakerA','speakerB'])$(id).oninput=()=>{changed();renderVideoPreview()};
async function listen(context=false){
  try{
    const start=+$('start').value,end=+$('end').value;
    exportEdit(project,start,end,project.segments,+$('volume').value,$('format').value);
    if(!$('audio').src||!Number.isFinite($('audio').duration))throw Error('元音声を読み込み、準備ができるまでお待ちください');
    if(end>$('audio').duration+0.1)throw Error('選択範囲が音声の長さを超えています');
    stopAt=Math.min($('audio').duration,end+(context?10:0));$('audio').currentTime=Math.max(0,start-(context?10:0));
    await $('audio').play();
  }catch(e){status(e.message)}
}
$('listen').onclick=()=>listen();$('context').onclick=()=>listen(true);
$('audio').ontimeupdate=()=>{updateTimelineClock();if($('livePreview').checked)renderVideoPreview();if(stopAt&&$('audio').currentTime>=stopAt){$('audio').pause();stopAt=null}};
function selection(){const edit=exportEdit(project,+$('start').value,+$('end').value,project.segments,+$('volume').value,$('format').value);edit.title=$('title').value;const bgm=$('bgmChoice').value;edit.bgm=bgm==='none'?{mode:'none'}:(bgm==='custom'?{mode:'custom',filename:customBgmName}:{mode:'builtin',id:bgm});edit.layout={offsets:readLayoutOffsets(layoutOffsets),preset:$('videoLayout').value,program_name:$('programName').value,episode_date:$('episodeDate').value,speaker_order:[$('speakerA').value,$('speakerB').value].filter(Boolean),speaker_icons:Object.fromEntries(Object.entries(project.speaker_icons||{}).filter(([name])=>edit.segments.some(s=>(s.speaker||'話者')===name)||[$('speakerA').value,$('speakerB').value].includes(name)))};if(edit.layout.preset!=='simple'&&edit.layout.speaker_order.length===2&&edit.layout.speaker_order[0]===edit.layout.speaker_order[1])throw Error('左右には別の話者を選択してください');return edit}
function download(data,name){const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
$('download').onclick=()=>{try{download(selection(),'clip-edit.json');status('Colab用の編集JSONを保存しました。再編集用には「作業全体を保存」も使ってください。')}catch(e){status(e.message)}};
$('saveSession').onclick=()=>{try{download({kind:'campus-voice-session',version:1,project,selection:selection()},'campus-voice-session.json');dirty=false;$('saveState').textContent='作業を保存しました';status('作業全体を保存しました。次回はこのJSONと元音声を読み込むと再開できます。')}catch(e){status(e.message)}};
$('clear').onclick=()=>{
  if(dirty&&!confirm('未保存の編集を破棄して消去しますか？'))return;
  stopSfx();$('sfxList').replaceChildren();$('bgmPreview').pause();if(bgmUrl)URL.revokeObjectURL(bgmUrl);bgmUrl=null;customBgmName='';$('customBgmFile').value='';$('bgmChoice').value='none';updateBgmPreview();project=null;dirty=false;stopAt=null;$('editor').hidden=true;$('audio').pause();$('audio').removeAttribute('src');$('audio').load();$('playingFile').textContent='元音声を選択してください';
  if(url)URL.revokeObjectURL(url);url=null;$('project').value='';$('audioFile').value='';$('candidates').replaceChildren();$('segments').replaceChildren();renderTimeline();renderMarkerList();
  status('読み込んだデータを消去しました。端末に保存済みのファイルは別途削除してください。');
};
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});

function updateDuration(){
  renderTimeline();
  renderVideoPreview();
  const duration=+$('end').value-+$('start').value;
  $('duration').textContent=Number.isFinite(duration)&&duration>0 ? `切り抜き範囲：元音声の${(+$('start').value).toFixed(1)}〜${(+$('end').value).toFixed(1)}秒 ／ ${duration.toFixed(1)}秒${duration<30||duration>60?' · おすすめは30〜60秒です':''}` : '開始・終了を確認してください';
}
function renderCandidates(){
  const root=$('candidates');root.replaceChildren();
  if(!project)return;
  const query=$('search').value.trim().toLowerCase();
  const candidates=project.candidates.filter(c=>`${c.title||''} ${c.summary||''} ${c.reason||''} ${project.segments.filter(s=>s.end>c.start&&s.start<c.end).map(s=>s.text).join(' ')}`.toLowerCase().includes(query));
  candidates.sort($('sort').value==='time' ? (a,b)=>a.start-b.start : (a,b)=>(b.score||0)-(a.score||0));
  $('candidateCount').textContent=`${candidates.length}件の候補`;
  if(!candidates.length){const empty=document.createElement('p');empty.textContent='候補がありません。検索を変えるか、開始・終了を手動で指定してください。';root.append(empty)}
  for(const [i,c] of candidates.entries()){
    const card=document.createElement('article');card.className='candidate';
    const heading=document.createElement('h3');heading.textContent=`${i+1}. ${c.title||'候補'}`;
    const detail=document.createElement('small');detail.textContent=`${clock(c.start)}〜${clock(c.end)} · ${(c.end-c.start).toFixed(1)}秒`;
    const summary=document.createElement('p');summary.className='candidate-summary';
    summary.textContent=c.summary ? `内容の要約${c.summary_method==='extractive-v1'?'（字幕から重要文を抜粋）':''}：${c.summary}` : '内容の要約：この解析データにはありません。新版Colabで候補を再計算すると追加されます。';
    const reason=document.createElement('details');
    const label=document.createElement('summary');label.textContent='この候補が選ばれた理由';reason.append(label);
    const list=document.createElement('ul');
    for(const text of (Array.isArray(c.reasons)&&c.reasons.length?c.reasons:[c.reason||'理由の情報がありません。'])){
      const item=document.createElement('li');item.textContent=text;list.append(item);
    }
    reason.append(list);
    const select=()=>{range(c.start,c.end);$('title').value=c.title||'';renderVideoPreview();changed()};
    const edit=document.createElement('button');edit.textContent='この範囲を編集';edit.onclick=()=>{select();$('title').focus()};
    const preview=document.createElement('button');preview.className='secondary';preview.textContent='前後を試聴';preview.onclick=()=>{select();listen(true)};
    card.append(heading,detail,summary,reason,edit,preview);root.append(card);
  }
}
function clock(value){const ticks=Math.round(value*10);return `${Math.floor(ticks/600)}:${((ticks%600)/10).toFixed(1).padStart(4,'0')}`}
$('search').oninput=renderCandidates;$('sort').onchange=renderCandidates;
$('useStart').onclick=()=>{if(Number.isFinite($('audio').duration)){range(Number($('audio').currentTime.toFixed(1)),+$('end').value);changed()}else status('元音声を先に選択してください')};
$('useEnd').onclick=()=>{if(Number.isFinite($('audio').duration)){range(+$('start').value,Number($('audio').currentTime.toFixed(1)));changed()}else status('元音声を先に選択してください')};

function renderSpeakers(){
  const root=$('speakers');root.replaceChildren();
  const speakers=[...new Set(project.segments.map(s=>s.speaker).filter(Boolean))];
  if(!speakers.length){root.textContent='話者は未推定です。字幕ごとの話者欄で入力できます。';return}
  for(const name of speakers){
    const label=document.createElement('label');label.textContent=`${name} の名前`;
    const input=document.createElement('input');input.value=name;input.setAttribute('aria-label',`${name}の名前`);
    const button=document.createElement('button');button.textContent='この話者をまとめて変更';button.className='secondary';
    button.onclick=()=>{const next=input.value.trim();if(!next){status('名前を入力してください');return}if(next!==name&&project.speaker_icons[name]){if(!project.speaker_icons[next])project.speaker_icons[next]=project.speaker_icons[name];delete project.speaker_icons[name]}for(const s of project.segments){if(s.speaker===name)s.speaker=next}changed();renderSegments();renderSpeakers();renderLayoutSpeakers();renderVideoPreview()};
    label.append(input,button);root.append(label);
  }
}

function renderLayoutSpeakers(preferred){
  const names=[...new Set(project.segments.filter(s=>!s.event).map(s=>s.speaker||'話者'))];
  const previous=preferred||[$('speakerA').value,$('speakerB').value];
  const assigned=[];
  for(const [i,id] of ['speakerA','speakerB'].entries()){
    $(id).replaceChildren();
    const empty=document.createElement('option');empty.value='';empty.textContent='未指定';$(id).append(empty);
    for(const name of names){const option=document.createElement('option');option.value=name;option.textContent=name;$(id).append(option)}
    const chosen=names.includes(previous[i])&&!assigned.includes(previous[i])?previous[i]:(names.find(name=>!assigned.includes(name))||'');
    $(id).value=chosen;assigned.push(chosen);
  }
}
function renderVideoPreview(){
  if(!project)return;
  const radio=$('videoLayout').value!=='simple';$('videoPreview').classList.toggle('is-pop',$('videoLayout').value==='radio-pop');$('videoPreview').hidden=!radio;$('previewNote').hidden=!radio;
  $('previewNote').textContent=$('format').value==='vertical'?'縦型の配置見本です。字幕の折り返しは動画生成時に文字数に合わせて調整します。':'縦型の配置見本です。正方形・横型では字幕を左右に並べる配置になります。';
  $('pvTitle').textContent=$('title').value||'ラジオ切り抜き';
  const selected=project.segments.filter(s=>s.end>+$('start').value&&s.start<+$('end').value);
  for(const [i,id] of ['speakerA','speakerB'].entries()){
    const name=$(id).value;const avatar=document.querySelector(i?'.pv-b':'.pv-a');avatar.replaceChildren();avatar.classList.remove('has-image');
    if(project.speaker_icons?.[name]){const image=document.createElement('img');image.alt=name+'のアイコン';image.src=project.speaker_icons[name];avatar.append(image);avatar.classList.add('has-image')}
    $('icon'+(i?'B':'A')).disabled=!name;$('removeIcon'+(i?'B':'A')).disabled=!project.speaker_icons?.[name];
    $('pvName'+(i?'B':'A')).textContent=name||'—';
    $('pvText'+(i?'B':'A')).textContent=($('livePreview').checked?selected.filter(s=>!s.event&&s.start<=$('audio').currentTime&&s.end>$('audio').currentTime).filter(s=>(s.speaker||'話者')===name).map(s=>s.text).join(' '):selected.find(s=>!s.event&&(s.speaker||'話者')===name)?.text)||($('livePreview').checked?'…':'ここに字幕が表示されます');
  }
  applyPreviewOffsets();
  $('pvProgram').textContent=$('programName').value||'Campus Voice';$('pvDate').textContent=$('episodeDate').value||'日程未設定';$('pvRange').textContent=`${clock(+$('start').value)}〜${clock(+$('end').value)}`;
}

async function setSpeakerIcon(file,side){
  if(!file)return;
  const owner=project;const name=$('speaker'+side).value;
  if(!owner||!name){status('先に画像を設定する話者を選択してください');return}
  try{
    if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>10*1024*1024)throw Error('10MB以下のPNG・JPEG・WebP画像を選択してください');
    const bitmap=await createImageBitmap(file);
    try{
      if(bitmap.width*bitmap.height>25_000_000)throw Error('画像が大きすぎます。小さい画像を選択してください');
      const edge=Math.min(bitmap.width,bitmap.height);const canvas=document.createElement('canvas');canvas.width=512;canvas.height=512;
      canvas.getContext('2d').drawImage(bitmap,(bitmap.width-edge)/2,(bitmap.height-edge)/2,edge,edge,0,0,512,512);
      const encoded=canvas.toDataURL('image/png');
      if(project!==owner)return;
      owner.speaker_icons[name]=encoded;changed();renderVideoPreview();status(name+'のアイコンを設定しました。作業全体を保存すると画像も残せます。');
    }finally{bitmap.close()}
  }catch(error){status(error.message)}
}
for(const side of ['A','B']){
  $('icon'+side).onchange=async event=>{const file=event.target.files[0];await setSpeakerIcon(file,side);event.target.value=''};
  $('removeIcon'+side).onclick=()=>{const name=$('speaker'+side).value;if(project&&name){delete project.speaker_icons[name];changed();renderVideoPreview();status(name+'の画像を削除しました。')}};
}

$('exportSubtitles').onclick=()=>{try{
 const kind=$('subtitleFormat').value;const edit=selection();const text=exportSubtitles(edit,kind);
 const address=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));
 const link=document.createElement('a');link.href=address;link.download='clip-subtitles.'+kind;link.click();setTimeout(()=>URL.revokeObjectURL(address),1000);
 status('字幕を書き出しました。移行先の音声・動画は、この切り抜き開始位置を0秒にそろえてください。');
}catch(error){status(error.message)}};

function applyPlaybackSpeed(){
 const speed=Number($('playbackSpeed').value);
 $('audio').defaultPlaybackRate=speed;$('audio').playbackRate=speed;
 $('audio').preservesPitch=true;
}
$('playbackSpeed').onchange=applyPlaybackSpeed;
$('audio').addEventListener('loadedmetadata',applyPlaybackSpeed);
$('audio').addEventListener('ratechange',()=>{
 const speed=String($('audio').playbackRate);
 if([...$('playbackSpeed').options].some(option=>option.value===speed))$('playbackSpeed').value=speed;
});

function updateSeekControls(){
 const ready=Boolean($('audio').src)&&Number.isFinite($('audio').duration)&&$('audio').duration>0;
 $('skipBack').disabled=!ready;$('skipForward').disabled=!ready;
}
for(const event of ['loadedmetadata','emptied','error'])$('audio').addEventListener(event,updateSeekControls);
function skipAudio(seconds){
 const audio=$('audio');
 if(!audio.src||!Number.isFinite(audio.duration))return;
 // A manual seek leaves the bounded candidate preview, preserving play/pause.
 stopAt=null;audio.currentTime=Math.max(0,Math.min(audio.duration,audio.currentTime+seconds));
}
$('skipBack').onclick=()=>skipAudio(-10);
$('skipForward').onclick=()=>skipAudio(10);

function updateBgmPreview(){
 const choice=$('bgmChoice').value,preview=$('bgmPreview');preview.pause();preview.removeAttribute('src');
 $('customBgmLabel').hidden=choice!=='custom';
 const source=choice==='custom'?bgmUrl:$('bgmChoice').selectedOptions[0]?.dataset.preview;
 preview.hidden=!source;if(source)preview.src=source;else preview.load();
 preview.volume=Math.max(0,Math.min(1,Number($('volume').value)||0));
 $('bgmHint').textContent=choice==='none'?'BGMは付けません。':choice==='custom'?(customBgmName?customBgmName+'：動画生成時に同じ音源をColab④で選んでください。':'自分のBGMを選ぶと試聴できます。動画生成時にもColab④で音源を選びます。'):'同梱BGMです。Colabで自動生成するため、BGMのアップロードは不要です。試聴はBGM単独です。';
}
$('bgmChoice').onchange=()=>{updateBgmPreview();if(project)changed()};
$('customBgmFile').onchange=event=>{
 const file=event.target.files[0];if(!file)return;
 if(bgmUrl)URL.revokeObjectURL(bgmUrl);bgmUrl=URL.createObjectURL(file);customBgmName=file.name;updateBgmPreview();if(project)changed();
};
$('volume').addEventListener('input',()=>{$('bgmPreview').volume=Math.max(0,Math.min(1,Number($('volume').value)||0))});
$('bgmPreview').addEventListener('play',()=>{$('audio').pause();stopAt=null});
$('audio').addEventListener('play',()=>{$('bgmPreview').pause()});

function timelineDuration(){
 const duration=$('audio').duration;
 return Number.isFinite(duration)&&duration>0?duration:(project?Math.max(...project.segments.map(s=>s.end),...project.candidates.map(s=>s.end)):0);
}
function seekToPoint(time){
 const audio=$('audio');if(!audio.src||!Number.isFinite(audio.duration))return;
 stopAt=null;audio.currentTime=Math.max(0,Math.min(audio.duration,time));updateTimelineClock();
}
function updateTimelineClock(){
 const audio=$('audio'),ready=Boolean(audio.src)&&Number.isFinite(audio.duration)&&audio.duration>0;
 $('timelineSeek').disabled=!ready;$('addMarker').disabled=!ready||!project;
 const duration=timelineDuration();$('timelineSeek').max=duration||1;$('timelineSeek').value=ready?audio.currentTime:0;
 $('timelineClock').textContent=ready?`${clock(audio.currentTime)} / ${clock(duration)}`:'音声を選ぶと印の位置へ移動できます';
 $('timelinePlayhead').style.left=(ready?audio.currentTime/duration*100:0)+'%';
}
function renderTimeline(){
 const root=$('timelineTrack');for(const item of root.querySelectorAll('.timeline-point'))item.remove();
 const duration=timelineDuration(),ready=Boolean($('audio').src)&&Number.isFinite($('audio').duration);
 if(project&&duration>0){
  function point(start,end,kind,label){
   if(start>duration||end<0)return;
   const button=document.createElement('button');button.type='button';button.className='timeline-point '+kind;
   button.style.left=(Math.max(0,start)/duration*100)+'%';button.style.width=Math.max(.5,(Math.min(duration,end)-Math.max(0,start))/duration*100)+'%';
   button.title=label;button.setAttribute('aria-label',label);button.disabled=!ready;
   button.onclick=()=>seekToPoint(start);root.append(button);
  }
  point(+$('start').value,+$('end').value,'point-range',`切り抜き開始 ${clock(+$('start').value)}`);
  for(const s of project.segments.filter(s=>s.event==='laughter'))point(s.start,s.end,'point-laughter',`笑い声 ${clock(s.start)}${s.needs_review?'・要確認':''}`);
  for(const e of project.sfx||[])point(e.time,e.time+SFX_LENGTHS[e.id],'point-sfx',`効果音 ${clock(e.time)}：${SFX_NAMES[e.id]}`);
  for(const m of project.markers||[])point(m.time,m.time,'point-note',`編集メモ ${clock(m.time)}：${m.label}`);
 }
 updateTimelineClock();
}
function renderMarkerList(){
 const root=$('markerList');root.replaceChildren();
 if(!project?.markers?.length){root.textContent='編集メモはまだありません。';return}
 for(const marker of project.markers){
  const row=document.createElement('div');row.className='marker-row';
  const jump=document.createElement('button');jump.type='button';jump.className='secondary';jump.textContent=clock(marker.time);jump.onclick=()=>seekToPoint(marker.time);
  const label=document.createElement('input');label.value=marker.label;label.maxLength=120;label.setAttribute('aria-label',clock(marker.time)+'の編集メモ');label.oninput=()=>{marker.label=label.value;changed()};
  const remove=document.createElement('button');remove.type='button';remove.className='secondary';remove.textContent='削除';remove.setAttribute('aria-label',clock(marker.time)+'の編集メモを削除');remove.onclick=()=>{project.markers=project.markers.filter(m=>m!==marker);changed();renderMarkerList()};
  row.append(jump,label,remove);root.append(row);
 }
}
$('addMarker').onclick=()=>{
 if(!project||!Number.isFinite($('audio').duration))return;
 project.markers.push({time:Number($('audio').currentTime.toFixed(1)),label:'編集ポイント'});project.markers.sort((a,b)=>a.time-b.time);changed();renderMarkerList();
};
$('timelineSeek').oninput=event=>seekToPoint(Number(event.target.value));
for(const event of ['loadedmetadata','emptied','error'])$('audio').addEventListener(event,renderTimeline);
new ResizeObserver(entries=>{document.documentElement.style.setProperty('--player-space',Math.ceil(entries[0].target.getBoundingClientRect().height+24)+'px')}).observe(document.querySelector('.audio-dock'));
renderTimeline();

function stopSfx(){for(const sound of activeSfx){sound.pause();sound.src=''}activeSfx.clear()}
function playSfx(id,volume){
 const source=document.querySelector(`[data-sfx="${id}"]`)?.dataset.source;if(!source)return;
 const sound=new Audio(source);sound.volume=volume;activeSfx.add(sound);
 sound.onended=()=>activeSfx.delete(sound);sound.onerror=()=>activeSfx.delete(sound);
 sound.play().catch(()=>{activeSfx.delete(sound);$('sfxStatus').textContent='効果音の試聴を開始できませんでした。もう一度ボタンを押してください。'});
}
for(const pad of document.querySelectorAll('[data-sfx]'))pad.onclick=()=>{
 const volume=Number($('sfxVolume').value),id=pad.dataset.sfx;
 if(!Number.isFinite(volume)||volume<0||volume>1){$('sfxStatus').textContent='音量は0〜1にしてください';return}
 if($('recordSfx').checked){
  if(!project||!Number.isFinite($('audio').duration)){$('sfxStatus').textContent='先に元音声を読み込んでください。試聴だけなら配置のチェックを外してください。';return}
  if(project.sfx.length>=500){$('sfxStatus').textContent='効果音は500件までです';return}
  const time=Number($('audio').currentTime.toFixed(3));const effect={id,time,volume};project.sfx.push(effect);playedSfx.add(effect);project.sfx.sort((a,b)=>a.time-b.time);changed();renderSfxList();
  $('sfxStatus').textContent=`${clock(time)}に「${SFX_NAMES[id]}」を追加しました。`+(time<+$('start').value||time>=+$('end').value?'現在の切り抜き範囲外なので、この動画には入りません。':'');
 }
 playSfx(id,volume);
};
function renderSfxList(){
 const root=$('sfxList');root.replaceChildren();
 if(!project?.sfx?.length){root.textContent='効果音はまだありません。';return}
 for(const effect of project.sfx){
  const row=document.createElement('div');row.className='sfx-event';
  const heading=document.createElement('strong');heading.textContent=SFX_NAMES[effect.id];
  const timeLabel=document.createElement('label');timeLabel.textContent='元音声の位置（秒）';const time=document.createElement('input');time.type='number';time.min='0';time.step='0.01';time.value=effect.time;time.onchange=()=>{const value=Number(time.value);if(!Number.isFinite(value)||value<0){time.value=effect.time;return}effect.time=value;changed()};timeLabel.append(time);
  const volumeLabel=document.createElement('label');volumeLabel.textContent='音量';const volume=document.createElement('input');volume.type='number';volume.min='0';volume.max='1';volume.step='0.05';volume.value=effect.volume;volume.onchange=()=>{const value=Number(volume.value);if(!Number.isFinite(value)||value<0||value>1){volume.value=effect.volume;return}effect.volume=value;changed()};volumeLabel.append(volume);
  const preview=document.createElement('button');preview.className='secondary';preview.type='button';preview.textContent='音だけ試聴';preview.onclick=()=>playSfx(effect.id,effect.volume);
  const jump=document.createElement('button');jump.className='secondary';jump.type='button';jump.textContent='この位置へ';jump.onclick=()=>seekToPoint(effect.time);
  const remove=document.createElement('button');remove.className='secondary';remove.type='button';remove.textContent='効果音を削除';remove.onclick=()=>{project.sfx=project.sfx.filter(e=>e!==effect);changed();renderSfxList()};
  row.append(heading,timeLabel,volumeLabel,preview,jump,remove);root.append(row);
 }
}
function tickSfx(){
 const audio=$('audio');if(audio.paused)return;
 const now=audio.currentTime;
 if(now>=lastSfxTime&&now-lastSfxTime<.5){
  for(const effect of project?.sfx||[])if(effect.time>=lastSfxTime&&effect.time<now&&!playedSfx.has(effect)){playedSfx.add(effect);playSfx(effect.id,effect.volume);}
 }
 lastSfxTime=now;sfxFrame=requestAnimationFrame(tickSfx);
}
$('audio').addEventListener('play',()=>{cancelAnimationFrame(sfxFrame);playedSfx=new WeakSet();lastSfxTime=$('audio').currentTime-.001;sfxFrame=requestAnimationFrame(tickSfx)});
for(const event of ['pause','seeking','emptied'])$('audio').addEventListener(event,()=>{stopSfx();playedSfx=new WeakSet();lastSfxTime=$('audio').currentTime});
$('livePreview').onchange=renderVideoPreview;

function needsSpeakerReview(segment){return !segment.event&&!segment.speaker_confirmed&&(!segment.speaker?.trim()||!segment.speaker_review||segment.speaker_review_requested||segment.speaker_review.needs_review)}
$('onlySpeakerReview').onchange=renderSegments;

const LAYOUT_SELECTORS={title:'.pv-title',speakerA:'.pv-a,.pv-na',speakerB:'.pv-b,.pv-nb',subtitleA:'.pv-ba',subtitleB:'.pv-bb',footer:'.pv-footer'};
function readLayoutOffsets(value){
 if(!value||typeof value!=='object'||Array.isArray(value))throw Error('配置データが不正です');
 for(const [key,offset] of Object.entries(value))if(!Object.hasOwn(LAYOUT_SELECTORS,key)||!offset||typeof offset!=='object'||Array.isArray(offset)||Object.keys(offset).some(k=>!['x','y'].includes(k))||['x','y'].some(k=>offset[k]!==undefined&&(!Number.isFinite(offset[k])||Math.abs(offset[k])>.2)))throw Error('配置データが不正です');
 return JSON.parse(JSON.stringify(value));
}
function syncLayoutInputs(){const offset=layoutOffsets[$('layoutPart').value]||{};$('layoutX').value=Math.round((offset.x||0)*1000)/10;$('layoutY').value=Math.round((offset.y||0)*1000)/10}
function applyPreviewOffsets(){
 const frame=$('videoPreview');
 $('layoutNotice').textContent=$('videoLayout').value==='simple'?'シンプル字幕ではパーツの配置編集は使いません。':'配置は作業JSONと動画に反映します。画面外の部分は出力サイズごとに補正します。';
 if(frame.hidden)return;
 for(const [group,selector] of Object.entries(LAYOUT_SELECTORS)){
  const offset=layoutOffsets[group]||{x:0,y:0};
  for(const node of frame.querySelectorAll(selector)){
   node.style.translate=`${(offset.x||0)*frame.clientWidth}px ${(offset.y||0)*frame.clientHeight}px`;
   node.dataset.layoutGroup=group;node.classList.toggle('layout-selected',$('layoutControls').open&&$('layoutPart').value===group);
  }
 }
 const groups=Object.entries(LAYOUT_SELECTORS).map(([key,selector])=>({key,boxes:[...frame.querySelectorAll(selector)].map(node=>node.getBoundingClientRect())}));
 const overlaps=groups.some((group,i)=>groups.slice(i+1).some(other=>group.boxes.some(a=>other.boxes.some(b=>a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top))));
 if(overlaps)$('layoutNotice').textContent+=' パーツが重なっています。配置を調整してください。';
}
function setLayoutOffset(group,x,y){
 if(!Number.isFinite(x)||!Number.isFinite(y))return;
 const frame=$('videoPreview'),box=frame.getBoundingClientRect();
 const parts=[...frame.querySelectorAll(LAYOUT_SELECTORS[group])];
 const positions=parts.map(node=>{node.style.translate='none';return node.getBoundingClientRect()});
 if(positions.length&&frame.clientWidth&&frame.clientHeight){
  x=Math.max((box.left+frame.clientLeft-Math.min(...positions.map(p=>p.left)))/frame.clientWidth,Math.min(x,(box.left+frame.clientLeft+frame.clientWidth-Math.max(...positions.map(p=>p.right)))/frame.clientWidth));
  y=Math.max((box.top+frame.clientTop-Math.min(...positions.map(p=>p.top)))/frame.clientHeight,Math.min(y,(box.top+frame.clientTop+frame.clientHeight-Math.max(...positions.map(p=>p.bottom)))/frame.clientHeight));
 }
 layoutOffsets[group]={x:Math.round(Math.max(-.2,Math.min(.2,x))*1000)/1000,y:Math.round(Math.max(-.2,Math.min(.2,y))*1000)/1000};syncLayoutInputs();applyPreviewOffsets();changed();
}
$('layoutPart').onchange=()=>{syncLayoutInputs();applyPreviewOffsets()};
for(const id of ['layoutX','layoutY'])$(id).onchange=()=>setLayoutOffset($('layoutPart').value,Number($('layoutX').value)/100,Number($('layoutY').value)/100);
$('resetLayoutPart').onclick=()=>{delete layoutOffsets[$('layoutPart').value];syncLayoutInputs();applyPreviewOffsets();changed()};
$('resetLayout').onclick=()=>{layoutOffsets={};syncLayoutInputs();applyPreviewOffsets();changed()};
$('layoutControls').ontoggle=applyPreviewOffsets;
let draggingLayout=null;
$('videoPreview').addEventListener('pointerdown',event=>{
 if(!$('layoutControls').open||$('videoLayout').value==='simple')return;
 const node=event.target.closest('[data-layout-group]');if(!node)return;
 event.preventDefault();const group=node.dataset.layoutGroup;$('layoutPart').value=group;syncLayoutInputs();
 draggingLayout={group,x:event.clientX,y:event.clientY,offset:{x:0,y:0,...layoutOffsets[group]}};
 $('videoPreview').setPointerCapture(event.pointerId);applyPreviewOffsets();
});
$('videoPreview').addEventListener('pointermove',event=>{
 if(!draggingLayout)return;const d=draggingLayout,frame=$('videoPreview');
 setLayoutOffset(d.group,d.offset.x+(event.clientX-d.x)/frame.clientWidth,d.offset.y+(event.clientY-d.y)/frame.clientHeight);
});
for(const event of ['pointerup','pointercancel'])$('videoPreview').addEventListener(event,()=>{draggingLayout=null});
new ResizeObserver(()=>applyPreviewOffsets()).observe($('videoPreview'));
