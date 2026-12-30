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

## First-time setup

1. Sign in to [Google Cloud](https://console.cloud.google.com/projectcreate) with the channel's Google account and create a project.
2. Enable the [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com).
3. Set up the [Google Auth Platform](https://console.cloud.google.com/auth/overview) with the audience **External**, then publish the app to production. In testing mode, Google ends the sign-in after 7 days.
4. Create a [client](https://console.cloud.google.com/auth/clients) of type **Desktop app** and download its JSON file.
5. Save that file as `~/.config/still-rolling-cinema/client_secret.json`. Never put it in this repository.
6. Run the script. It opens Google's sign-in page the first time. Google warns that the app is not verified, which is expected for your own app.

## Uploads stay private until Google approves the project

YouTube [locks videos from unaudited API projects as private](https://developers.google.com/youtube/v3/docs/videos/insert). Ask for approval with the [audit form](https://support.google.com/youtube/contact/yt_api_form). Until then, test with one video only: a locked video may have to be uploaded again another way.

## Test the script

```bash
python3 test_upload.py
```
