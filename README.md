# Still Rolling Cinema

Finished Shorts for the Still Rolling Cinema YouTube channel, and the Google Apps Script that publishes them. Photo and music credits are in the text file next to each video.

[About the tool](https://aneer2255.github.io/stillrollingcinema/) · [Privacy policy](https://aneer2255.github.io/stillrollingcinema/privacy.html) · [Terms](https://aneer2255.github.io/stillrollingcinema/terms.html). It uses YouTube API Services, and using it means you agree to the [YouTube Terms of Service](https://www.youtube.com/t/terms).

## Publish automatically

`apps-script/Code.gs` runs on Google Apps Script. Every hour it uploads the next new name in `queue.txt`, one at a time, and never the same title twice. It needs no stored keys.

1. Sign in at https://script.google.com/home/projects/create with the channel's account.
2. Replace the sample code with `apps-script/Code.gs` and save.
3. In **Project Settings**, show `appsscript.json` in the editor, then replace its contents with `apps-script/appsscript.json` and save.
4. Choose `setup` in the function list, press **Run** and allow access. This publishes the first queued Short straight away.

Run `stop` to switch it off. Check it with `node apps-script/test.js`.

## Limits

- YouTube allows [100 uploads a day](https://developers.google.com/youtube/v3/docs/videos/insert) for each Google Cloud project by default. The channel's own daily limit also applies, and can be lower.
- Uploads can be public without an audit. Google [removed that restriction](https://developers.google.com/youtube/v3/revision_history) on 2 November 2026.
