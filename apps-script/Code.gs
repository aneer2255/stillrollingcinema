// Still Rolling Cinema uploader for Google Apps Script (script.google.com).
// Every hour it reads queue.txt on GitHub and puts one new Short on the channel.
// Needs appsscript.json from the same folder. Run "setup" once. Run "stop" to switch it off.
const RAW = 'https://raw.githubusercontent.com/aneer2255/stillrollingcinema/main/';
const CHANNEL = '@stillrollingcinema';

function setup() {
  myChannel(); // stops here if this is the wrong channel
  stop();
  // Started by hand, so try unfinished uploads again. Titles already on the channel are still skipped.
  const done = PropertiesService.getScriptProperties(), all = done.getProperties();
  Object.keys(all).filter(k => /^started/.test(all[k])).forEach(k => done.deleteProperty(k));
  ScriptApp.newTrigger('publishNext').timeBased().everyHours(1).create();
  publishNext();
}

function stop() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
}

function publishNext() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return console.log('Another upload is running.');
  try {
    const channel = myChannel(), done = PropertiesService.getScriptProperties();
    const names = get('queue.txt').getContentText().split('\n').map(s => s.trim()).filter(s => /^[a-z0-9-]+$/.test(s));
    for (const name of names) {
      if (done.getProperty(name)) continue;
      const v = details(get('videos/' + name + '.txt').getContentText());
      const live = titles(channel);
      if (live.includes(v.snippet.title)) {
        done.setProperty(name, 'already on the channel');
        continue;
      }
      const blob = get('videos/' + name + '.mp4').getBlob(), url = begin(v);
      // Marked before sending, so that a failure in the middle can never post it twice.
      done.setProperty(name, 'started ' + new Date().toISOString());
      const id = send(url, blob);
      done.setProperty(name, id);
      return console.log('Published: https://www.youtube.com/shorts/' + id);
    }
    console.log('Nothing new to publish.');
  } finally {
    lock.releaseLock();
  }
}

function myChannel() {
  const c = (YouTube.Channels.list('snippet,contentDetails', {mine: true}).items || [])[0];
  const handle = c ? c.snippet.customUrl : 'no channel';
  if (String(handle).toLowerCase() !== CHANNEL) throw new Error('This account opens ' + handle + ', not ' + CHANNEL + '. Nothing was uploaded.');
  return c;
}

function titles(channel) {
  const list = YouTube.PlaylistItems.list('snippet', {playlistId: channel.contentDetails.relatedPlaylists.uploads, maxResults: 50});
  return (list.items || []).map(i => i.snippet.title);
}

function get(path) {
  return UrlFetchApp.fetch(RAW + path); // throws unless the answer is 200
}

function details(text) {
  const [title, tags, , ...rest] = text.replace(/\r/g, '').split('\n');
  if (!title || title.length > 100 || !/^Tags:/.test(tags)) throw new Error('The text file is not in the right form.');
  return {
    snippet: {title: title.trim(), description: rest.join('\n').trim(), tags: tags.slice(5).split(',').map(s => s.trim()).filter(String), categoryId: '24'},
    status: {privacyStatus: 'public', selfDeclaredMadeForKids: false},
  };
}

function begin(video) {
  const start = UrlFetchApp.fetch('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', {
    method: 'post', contentType: 'application/json; charset=utf-8', payload: JSON.stringify(video),
    headers: {Authorization: 'Bearer ' + ScriptApp.getOAuthToken(), 'X-Upload-Content-Type': 'video/mp4'},
  });
  const headers = start.getHeaders();
  return headers.Location || headers.location;
}

function send(url, blob) {
  const answer = UrlFetchApp.fetch(url, {method: 'put', contentType: 'video/mp4', payload: blob.getBytes()});
  return JSON.parse(answer.getContentText()).id;
}
