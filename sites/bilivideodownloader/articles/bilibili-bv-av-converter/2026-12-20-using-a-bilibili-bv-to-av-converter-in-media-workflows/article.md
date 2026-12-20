---
title: "Using a Bilibili BV to AV Converter in Media Workflows"
subtitle: "How to translate Bilibili video identifiers across spreadsheets, archives, and API scripts without sending network requests."
description: "Learn how to use a Bilibili BV to AV converter to clean datasets, resolve old links, and check IDs without sending requests to Bilibili servers."
tags: ["bilibili", "video archiving", "data workflows", "video ids"]
tool: "Bilibili BV â AV converter"
tool_url: "https://bilivideodownloader.com/bilibili-bv-av-converter/"
angle: "workflow guide: where this tool fits in a bigger task"
focus_keyword: "Bilibili BV to AV converter"
yoast: "{'ok': True, 'focus_keyphrase': 'Bilibili BV to AV converter', 'density': 0.2, 'uses': 4, 'checks': {'keyphrase_in_title': True, 'keyphrase_in_meta': True, 'keyphrase_in_first_paragraph': True, 'keyphrase_in_2plus_subheadings': True, 'density_ok': True, 'meta_length_ok': True}, 'gaps': [], 'warnings': []}"
generated_at: "2026-12-20T15:46:40+00:00"
words: "2126"
platform: "telegraph"
variant_of: "sites/bilivideodownloader/articles/bilibili-bv-av-converter/2026-12-20-bilibili-bv-to-av-conversion-guide-for-web-developers"
model: "gemini-3.8-flash"
links: "{'kept': [{'anchor': 'Bilibili BV to AV converter', 'url': 'https://bilivideodownloader.com/bilibili-bv-av-converter/'}, {'anchor': 'Bilibili BV to AV converter', 'url': 'https://bilivideodownloader.com/bilibili-bv-av-converter/'}, {'anchor': 'Bilibili to MP3 Converter and Audio Downloader', 'url': 'https://bilivideodownloader.com/bilibili-to-mp3/'}, {'anchor': 'Bilibili M4S to MP4 converter', 'url': 'https://bilivideodownloader.com/bilibili-m4s-to-mp4/'}, {'anchor': 'Danmaku XML to ASS converter', 'url': 'https://bilivideodownloader.com/bilibili-danmaku-xml-to-ass/'}], 'removed': []}"
screenshots: ["{'file': 'tool-interface.png', 'alt': 'Bilibili BV â\\x86\\x94 AV converter tool interface on BiliVideoDownloader with main tool area and the Convert button highlighted'}", "{'file': 'page-guide.png', 'alt': 'Bilibili BV â\\x86\\x94 AV converter guide section on BiliVideoDownloader with the \"When you need the other ID\" heading highlighted'}", "{'file': 'full-page.png', 'alt': 'Bilibili BV â\\x86\\x94 AV converter on BiliVideoDownloader: full page view including the tool and its guide'}"]
---

# Using a Bilibili BV to AV Converter in Media Workflows

*How to translate Bilibili video identifiers across spreadsheets, archives, and API scripts without sending network requests.*

Always record the numeric identifier whenever you bookmark or catalog a video from an online platform. Video sites sometimes update their link formats, and relying on only one style of web address can break your personal spreadsheets, research databases, or archival records over time. Using a dedicated [Bilibili BV to AV converter](https://bilivideodownloader.com/bilibili-bv-av-converter/) allows you to switch between identifier formats instantly and keep your records intact.

Bilibili made a major platform change on 23 March 2020 by replacing its traditional numeric identifiers with alphanumeric codes. For more than a decade before that change, users shared links containing sequential numbers labeled as av IDs. Today, modern web browsers display a 12-character string known as a BV ID. While both formats still point to the exact same content on the site, different tools, APIs, and community platforms require different inputs.

When you manage digital media collections, organize research links, or run custom data scripts, you will run across both identifier formats constantly. Knowing how to translate them on your local machine helps you avoid broken entries, find duplicate links in your lists, and build clean tracking systems.

**Key takeaways**
- Bilibili switched from sequential av numbers to 12-character BV strings in March 2020, but every video retains both identifiers.
- Converting between BV and av formats relies on a mathematical formula that runs directly in your browser without contacting Bilibili servers.
- The converter handles full video links, multi-part parameters, and standalone IDs, but it does not resolve redirected short links or anime season codes.
- Browser-based conversion confirms the exact mathematical ID match, though it cannot check whether a video is deleted, private, or region-restricted.

## When you need a Bilibili BV to AV converter

Older forum discussions, personal blog entries, and media wikis written before early 2020 reference videos solely by their av numbers. If you read an older guide that mentions av2 or av170001, you might want to turn that number into a modern BV address to match newer organizational templates. Converting the number gives you the direct BV link format that modern desktop and mobile browsers generate.

![Bilibili BV â AV converter tool interface on BiliVideoDownloader with main tool area and the Convert button highlighted](screenshots/tool-interface.png)
*Figure 1: The Bilibili BV â AV converter on BiliVideoDownloader, as it looks when the page opens.*

A second common situation involves data management. Many developers and data archivists extract video information directly from Bilibili's public interface or documentation endpoints. The internal system continues to refer to the legacy av number as `aid`. If your data collection script exports `aid` values into a spreadsheet, you cannot simply paste those raw numbers into a standard web browser address bar without adding prefixes. You need a fast way to generate the modern BV ID so team members can click open links directly.

The reverse need is just as common. When someone provides a modern BV link, your tracking database might already use the numeric `aid` as its primary sorting key. Running the link through a [Bilibili BV to AV converter](https://bilivideodownloader.com/bilibili-bv-av-converter/) produces the exact numeric value you need to index the entry properly.

Finally, conversion helps identify duplicate submissions. Two community members might send you links that look completely different on the surface. One person might share an old link like `bilibili.com/video/av170001`, while another shares a link with a 12-character BV code. Because the formats look unrelated, a spreadsheet string search will not catch the match. Converting both into the same format reveals immediately whether they point to the same upload.

## How BV and av identifiers relate

Until 23 March 2020, Bilibili assigned a strictly sequential integer to every new upload. This number was known as the av ID. Sequential numbering offered simple tracking, but it also made it trivial for outside scrapers to estimate total platform uploads, track daily upload rates, and crawl the entire site systematically. To limit that kind of direct crawling, Bilibili switched its display format to a 12-character string starting with the letters "BV".

Despite the cosmetic change, the underlying database was not replaced. The av number remained the fundamental identifier within the platform architecture. Bilibili simply wrapped that integer inside an encoding algorithm. A BV ID is the original av number passed through a fixed XOR operation, encoded using base-58 characters, with several specific character positions rearranged.

Because this process is a deterministic mathematical transformation, it does not rely on a dynamic lookup table. There is no remote database query needed to figure out which BV ID belongs to which av number. Any machine that runs the mathematical formula can compute the matching identifier instantly, with zero network traffic.

The original conversion formula published by users in early 2020 supported av numbers up to roughly 2^30. As video uploads grew over the following years, newer uploads exceeded that mathematical ceiling. The algorithm was updated to support numbers up to 2^51. The converter uses this updated formula, ensuring that newer uploads convert with the same precision as legacy uploads.

## Step-by-step conversion in an archiving workflow

Integrating identifier conversion into your regular archiving pipeline takes only a few seconds per item. You can follow this sequence whenever you verify or document a batch of Bilibili media sources.

1. Copy the source link or raw identifier from your reference material. This can be an old link from a message board, an `aid` value from an API response, or a modern BV URL from your browser address bar.
2. Open the converter page in your browser. The tool loads the calculation logic into your local session, meaning it works even if you disconnect your network connection afterward.
3. Paste the text into the single input field. The tool accepts bare numbers (such as `170001`), strings with prefixes (such as `av170001` or `BV17x411w7KC`), and complete web links.
4. Review the generated output boxes. The page instantly displays the standard BV ID, the corresponding av number, and fully formatted web links for both versions.
5. Copy the desired format into your notes, script configuration, or spreadsheet column.

If you work with multi-part videos, you can paste URLs that include part parameters, such as `?p=2`. The tool preserves the page parameter so you do not lose track of the specific video segment you are analyzing.

## Input formats and conversion behavior

Not all links found on the web can be processed purely by local mathematics. The converter accepts direct video links, but it intentionally ignores specialized link types that rely on remote database redirects or separate numbering formats. The table below outlines how common input types behave.

| Input format | Example format | Conversion support | Processing notes |
| --- | --- | --- | --- |
| Raw av number | `av2` or `2` | Supported | Produces matching BV ID and complete web links. |
| Full BV identifier | `BV17x411w7KC` | Supported | Case-sensitive after the prefix; computes numeric av ID. |
| Full site URL | `bilibili.com/video/BV17x411w7KC` | Supported | Extracts the ID from the URL path automatically. |
| Multi-part URL | `bilibili.com/video/av2?p=2` | Supported | Retains the specific part number in the converted URLs. |
| Short redirect link | `b23.tv/xxxxxx` | Not supported | Hides ID behind a server redirect; requires network query. |
| Bangumi episode ID | `ep12345` | Not supported | Uses an anime-specific numbering scheme, not an av ID. |
| Bangumi season ID | `ss12345` | Not supported | Uses a separate season scheme, not an av ID. |

## Why use an offline Bilibili BV to AV converter

Privacy and speed are the primary benefits of running calculations on your own computer. Because the algorithm performs pure arithmetic, the page never transmits your pasted links to an external server. If you are cataloging unlisted links, organizing internal project documentation, or checking large numbers of URLs, your browsing patterns stay entirely within your local browser session.

![Bilibili BV â AV converter guide section on BiliVideoDownloader with the "When you need the other ID" heading highlighted](screenshots/page-guide.png)
*Figure 2: The guide section on the Bilibili BV â AV converter page.*

It is equally important to understand what the converter cannot tell you. Because it does not send requests to Bilibili, it cannot check whether a video is still active. It cannot retrieve the video title, upload date, view count, or account name. If an uploader deleted a video three years ago, its BV ID can still be calculated from its av number mathematically, but opening the resulting link on Bilibili will simply return a page stating that the video is unavailable.

The same limitation applies to regional restrictions and visibility settings. The mathematical conversion succeeds regardless of whether the video is public, members-only, or geo-locked. To confirm that the media file is actually playable, you must open the generated link directly on the Bilibili platform.

Once you have verified the correct link and confirmed the video is active, you can move forward with subsequent workflow steps. For example, if you need to extract an audio track for language study or transcription, you can pass the clean link to a [Bilibili to MP3 Converter and Audio Downloader](https://bilivideodownloader.com/bilibili-to-mp3/). If you already have cached video streams on your storage drive, you might process them using a [Bilibili M4S to MP4 converter](https://bilivideodownloader.com/bilibili-m4s-to-mp4/), or extract overlay comments using a [Danmaku XML to ASS converter](https://bilivideodownloader.com/bilibili-danmaku-xml-to-ass/). Having the correct, unambiguous video ID makes organizing those secondary files much cleaner.

## Handling case sensitivity and short links

When working with BV IDs, character casing matters. The leading prefix is forgiving: the converter accepts either uppercase `BV` or lowercase `bv`. However, all 10 characters following that prefix are strictly case-sensitive. For example, `BV17x411w7KC` points to a valid calculation, while changing a single lowercase letter to uppercase, such as `BV17X411w7KC`, results in a completely different identifier or an invalid calculation.

This strictness comes directly from the base-58 encoding standard. Base-58 uses uppercase letters, lowercase letters, and numbers, omitting only a few ambiguous characters like zero, uppercase O, uppercase I, and lowercase l to avoid visual confusion. When you copy BV codes manually from video player overlays, take care not to alter the casing of individual letters.

Short links generated by the Bilibili mobile app use the `b23.tv` domain. These addresses do not contain the video ID in their text. Instead, they act as forwarding pointers that tell your browser to contact Bilibili's routing servers and request the actual destination URL. Because this conversion tool runs strictly offline without network requests, it cannot resolve `b23.tv` links. To handle short links, open them in a standard browser window to allow the redirect to finish, then copy the resulting `bilibili.com/video/` address into the converter.

## Frequently Asked Questions

### Can this tool tell me if a video has been deleted?

No. The conversion uses local arithmetic in your browser and does not send requests to Bilibili. Because it never communicates with the platform servers, it cannot verify whether a video still exists, whether it has been set to private, or whether it is blocked in your geographic region. You must open the generated link in your browser to check the video status.

### Why do b23.tv short links fail in the converter?

Short links using the `b23.tv` domain do not contain the underlying av or BV identifier in their text. They require an active web request to Bilibili servers to determine which full URL they redirect to. Because this tool performs calculations entirely on your local device without external requests, it cannot follow redirects. You should paste short links into a standard browser or the main video downloader to resolve them first.

### Are BV IDs case sensitive?

Yes, the 10 characters following the prefix are case-sensitive. `BV17x411w7KC` and `BV17X411w7KC` represent different mathematical values because base-58 encoding distinguishes between lowercase and uppercase letters. The initial prefix itself is flexible; the tool accepts both `BV` and lowercase `bv`.

### Does the converter work with anime episodes using ep or ss IDs?

No. Bilibili assigns special episode identifiers (`ep`) and season identifiers (`ss`) to licensed anime and professional media releases under its Bangumi section. These identifiers belong to an entirely separate indexing structure and are not mathematical variations of av numbers. The converter only processes standard user-uploaded video IDs.

### What is the highest av number this tool can calculate?

The formula implemented in this tool stays accurate for av numbers up to 2^51. The earliest conversion formula released by community members in 2020 broke down once video numbers crossed 2^30. This converter incorporates the updated platform calculation, so it correctly computes identifiers for both older archives and recent uploads.

## Final Thoughts

Managing digital archives and media links requires clean, consistent data. Because Bilibili maintains two parallel identifier systems for every upload, having a reliable conversion step prevents broken records and duplicate entries across your projects.

To keep your video collection organized, test your current list of reference links. Take an older `aid` number or an existing BV code, run it through the conversion form, and check that both identifier styles match your tracking sheet before moving forward with file downloads or cataloging.
