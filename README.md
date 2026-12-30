# Still Rolling Cinema

Finished Shorts for the Still Rolling Cinema YouTube channel, and a script that uploads them. Photo and music credits are in the text file next to each video.

## Upload a Short

```bash
python3 upload.py next
```

This uploads the next video that is not on YouTube yet, with its title, tags, description and credits. It refuses to upload to any other channel.

| Command | What it does |
|---|---|
| `python3 upload.py` | Lists the videos and what has been uploaded |
| `python3 upload.py NAME` | Uploads `videos/NAME.mp4` |
| `python3 upload.py next --private` | Uploads as private (`--unlisted` also works) |
| `python3 upload.py next --at "2027-01-05 18:30"` | Publishes at that time |
| `python3 upload.py --sign-out` | Removes the tool's access to the channel and deletes the saved sign-in |

[About the tool](https://aneer2255.github.io/stillrollingcinema/) · [Privacy policy](https://aneer2255.github.io/stillrollingcinema/privacy.html) · [Terms](https://aneer2255.github.io/stillrollingcinema/terms.html). It uses YouTube API Services, and using it means you agree to the [YouTube Terms of Service](https://www.youtube.com/t/terms).

## Publish automatically

`apps-script/Code.gs` runs on Google Apps Script. Every hour it uploads the next new name in `queue.txt`, one at a time, and never the same title twice. It needs no stored keys.

1. Sign in at https://script.google.com/home/projects/create with the channel's account.
2. Replace the sample code with `apps-script/Code.gs` and save.
3. In **Project Settings**, show `appsscript.json` in the editor, then replace its contents with `apps-script/appsscript.json` and save.
4. Choose `setup` in the function list, press **Run** and allow access. This publishes the first queued Short straight away.

Run `stop` to switch it off. Check it with `node apps-script/test.js`.

## Backup: GitHub Actions

Put a video's name in `publish.txt`, push to `main`, then start **Publish to YouTube** on the [Actions page](https://github.com/aneer2255/stillrollingcinema/actions). It uploads the video and records the link in `uploaded.json`. Options go on the same line, such as `my-video --at "2027-01-05 19:30"` (India time).

## First-time setup

Everything works in a phone or computer browser. By adding the secrets in step 6, you agree to the [privacy policy](https://aneer2255.github.io/stillrollingcinema/privacy.html), the [terms](https://aneer2255.github.io/stillrollingcinema/terms.html) and the [YouTube Terms of Service](https://www.youtube.com/t/terms).

1. Sign in to [Google Cloud](https://console.cloud.google.com/projectcreate) with the channel's Google account and create a project. Billing is not needed.
2. Enable the [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com).
3. Set up the [Google Auth Platform](https://console.cloud.google.com/auth/overview) with the audience **External**. Then open [Audience](https://console.cloud.google.com/auth/audience) and choose **Publish app**. In testing mode, the sign-in ends after 7 days.
4. Create a [client](https://console.cloud.google.com/auth/clients) of type **Web application**. Under **Authorized redirect URIs**, add `https://developers.google.com/oauthplayground`. Keep its client ID and client secret at hand.
5. Open Google's [OAuth Playground](https://developers.google.com/oauthplayground/) and get a refresh token:
   - Open the gear icon, tick **Use your own OAuth credentials** and enter the client ID and secret.
   - In step 1's own-scopes box, enter `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly` and choose **Authorize APIs**.
   - Sign in and choose the Still Rolling Cinema channel. Google warns that the app is not verified, which is expected for your own app: choose **Advanced**, then continue.
   - Choose **Exchange authorization code for tokens** and copy the **refresh token**.
6. Add three [repository secrets](https://github.com/aneer2255/stillrollingcinema/settings/secrets/actions/new): `YT_CLIENT_ID`, `YT_CLIENT_SECRET` and `YT_REFRESH_TOKEN`. GitHub encrypts them and never shows them again. Never put them in a file, an issue or a chat.

To remove the access, delete the app in [Google's security settings](https://myaccount.google.com/permissions) and delete the three secrets.

To run the script on a computer instead, create a client of type **Desktop app** in step 4, save its JSON file as `~/.config/still-rolling-cinema/client_secret.json` and skip steps 5 and 6.

## Limits

- YouTube allows [100 uploads a day](https://developers.google.com/youtube/v3/docs/videos/insert) for each Google Cloud project by default. The channel's own daily limit also applies, and can be lower.
- Uploads can be public without an audit. Google [removed that restriction](https://developers.google.com/youtube/v3/revision_history) on 2 November 2026.

## Test the script

```bash
python3 test_upload.py
```
