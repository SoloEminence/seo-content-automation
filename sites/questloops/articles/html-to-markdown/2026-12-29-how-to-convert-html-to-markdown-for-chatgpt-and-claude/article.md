---
title: "How to Convert HTML to Markdown for ChatGPT and Claude"
subtitle: "Clean web page code, strip unwanted scripts, and save prompt tokens using a browser-based converter."
description: "Learn how to convert HTML to Markdown to save tokens, strip unwanted layout scripts, and clean web text for ChatGPT and Claude."
tags: ["HTML to Markdown", "LLM Tokens", "ChatGPT", "Claude", "RAG"]
tool: "HTML to Markdown Converter for LLMs"
tool_url: "https://questloops.com/html-to-markdown/"
angle: "step-by-step beginner tutorial"
focus_keyword: "convert HTML to Markdown"
yoast: "{'ok': True, 'focus_keyphrase': 'convert HTML to Markdown', 'density': 0.3, 'uses': 5, 'checks': {'keyphrase_in_title': True, 'keyphrase_in_meta': True, 'keyphrase_in_first_paragraph': True, 'keyphrase_in_2plus_subheadings': True, 'density_ok': True, 'meta_length_ok': True}, 'gaps': [], 'warnings': []}"
generated_at: "2026-12-28T21:58:15+00:00"
words: "1819"
model: "gemini-3.5-flash"
---

# How to Convert HTML to Markdown for ChatGPT and Claude

*Clean web page code, strip unwanted scripts, and save prompt tokens using a browser-based converter.*

Web pages are full of layout code that large language models do not need to process. When you copy raw HTML source code into an AI prompt, thousands of input tokens are consumed by navigation headers, tracking scripts, cookie consent forms, and CSS styling rules rather than the core body text. Learning how to [convert HTML to Markdown](https://questloops.com/html-to-markdown/) cleans away this unnecessary markup while preserving essential headings, tables, links, and code blocks.

Markdown gives models like ChatGPT, Claude, and Gemini a clean structure without wasting context space. Standard web pages often contain thousands of characters of markup surrounding a few hundred words of actual reading material. Passing raw code forces the model to read useless menu links, which can cause the AI to reference website footers or sidebar buttons in its response.

Using an online tool to [convert HTML to Markdown](https://questloops.com/html-to-markdown/) helps you lower API input costs and fit much longer documents into a single prompt context window. This step-by-step tutorial explains how to convert web pages into formatted text, adjust content options, and evaluate token savings.

**Key takeaways**
- Converting web pages to Markdown strips headers, footers, scripts, and styling rules while keeping core content.
- Browser-based conversion processes all text locally so your data is never uploaded to external servers.
- Token metrics instantly show the difference in context size between raw HTML and clean Markdown.
- Headings, lists, code blocks, and structured tables convert into standard GitHub-flavoured syntax.

## Why You Should Convert HTML to Markdown Before Prompting

AI language models treat every single character in your prompt as an input token. Standard web pages contain a heavy layer of visual formatting, JavaScript functions, SVG icons, and complex layout wrappers. None of these elements add value when you ask a model to summarize an article, analyze technical documentation, or extract information from a table.

When you send raw HTML to an API or chat interface, you pay for every line of code. For example, a heavy documentation page or encyclopedia entry can take up thousands of extra tokens just for site layout elements. Stripping those extra tags leaves room in your context window for actual text, allowing you to attach longer documents or multi-page guides to a single chat session.

Markdown acts as an ideal format for AI models. Plain text loses structural information like table rows, code indentation, and heading levels. Markdown keeps these structural cues using simple text symbols like hash marks for titles, asterisks for lists, and pipe characters for table columns. This keeps your data organized without cluttering the prompt.

![HTML to Markdown Converter for LLMs tool interface on QuestLoops with main tool area and the upload area highlighted](screenshots/tool-interface.png)
*Figure 1: First view of the HTML to Markdown Converter for LLMs page on QuestLoops (highlighted: main tool area, the upload area).*

## Step 1: Copy the HTML Source From Any Web Page

Before converting content, you must extract the HTML markup from your target website. There are two quick ways to gather HTML directly from your browser.

1. View the full page source. Open the web page in your browser and press **Ctrl+U** on Windows or Linux, or **Cmd+Option+U** on macOS. This opens the entire underlying HTML document in a new tab. Select all text with **Ctrl+A** or **Cmd+A**, then copy it to your clipboard.
2. Inspect a specific section of the page. If you only want to process a single article body, table, or documentation block, right-click that section on the page and select **Inspect**. In the developer tools panel that opens, right-click the highlighted HTML element, select **Copy**, and choose **Copy outerHTML**.

If you already saved a web page to your local computer as an `.html` file, you do not need to open it in a text editor first. You can load saved files directly inside the converter interface.

## Step 2: How to Convert HTML to Markdown in the Tool

Once you have your HTML code ready, open the HTML to Markdown Converter for LLMs in your web browser. The interface features a clean layout designed for fast, local text processing.

1. Paste your copied code into the HTML text box on the page. Alternatively, use the file upload option to select an `.html` file from your computer.
2. Review the conversion settings. By default, the tool applies settings that extract main content, keep hyperlinks, and hide inline images.
3. Toggle options based on your prompt requirements:
   - Check or uncheck **Keep links** to retain or strip hyperlink addresses.
   - Check or uncheck **Keep images** to preserve image tags or remove them.
   - Leave main content filtering active to automatically purge navigation bars, page footers, sidebars, forms, and hidden tags.

The conversion happens instantly in your browser. Nothing is sent to an outside server, so private web pages and internal team documents remain secure on your device.

![HTML to Markdown Converter for LLMs working area on QuestLoops with the upload area highlighted](screenshots/tool-panel.png)
*Figure 2: Close-up of the HTML to Markdown Converter for LLMs controls (highlighted: the upload area).*

## Step 3: Check Token Savings and Export Your Markdown

As soon as the conversion finishes, the tool displays side-by-side token counts for the original HTML and the converted output. This comparison reveals exactly how much space you save before sending text to ChatGPT or Claude.

| Feature or Option | Function in Converter | Output Behavior |
| --- | --- | --- |
| Headings and lists | Preserves structure | Uses `#` for headings and `*` for list items |
| Scripts, styles, and SVG icons | Automatic removal | Completely purged from converted output |
| GitHub-flavoured tables | Formats grid data | Uses pipe `|` characters and dash dividers |
| Unformatted tables | Preserves layout | Retained as raw HTML if header row is missing |
| Navigation and footers | Main content filtering | Stripped out to leave core article text |

Reviewing the token count helps you verify that unnecessary code was removed. You can then export your clean Markdown using one of two methods:

1. Click **Copy Markdown** to place the converted text directly onto your clipboard. Open your chat interface, press **Ctrl+V** or **Cmd+V**, and send your prompt.
2. Click the download button to save the text as an `.md` file on your computer. This file format is ready for local storage, code editors, or document repositories.

If you ever need to turn chat responses back into shareable documents after receiving your answer, you can also convert AI outputs using specialized tools like a [ChatGPT to PDF Converter with Tables and Math](https://questloops.com/chatgpt-to-pdf/) or a [ChatGPT to Word Converter: Equations & Tables](https://questloops.com/chatgpt-to-word/).

## How Content Elements Convert to Markdown

Understanding how specific HTML elements turn into Markdown symbols ensures your formatted prompts remain clean and readable for language models.

### Headings, Lists, and Blockquotes
HTML tags like `<h1>`, `<h2>`, `<ul>`, `<ol>`, and `<blockquote>` turn into standard Markdown syntax. Main titles receive hash symbols (`#`), bullet lists use asterisks (`*`), and blockquotes start with right angle brackets (`>`).

### Code Blocks and Formatting
Inline code tags like `<code>` convert to single backticks, while preformatted block tags `<pre>` turn into fenced code blocks with triple backticks. This preserves exact indentation for programming scripts and configuration files.

### Web Links and Relative Paths
Hyperlinks convert into standard bracketed Markdown syntax like `Link Text`. However, if the source HTML uses relative paths such as `/pricing` or `../about`, the converter leaves those paths as relative URLs. If the Markdown will be read outside the original site, you must manually prepend the site domain to those links.

### HTML Tables and Header Rows
The converter follows GitHub-flavoured Markdown syntax for tables. A valid Markdown table requires a distinct header row followed by a line of dash dividers separating column names from data rows. If an HTML table does not designate its first row as a header using `<th>` tags, the converter keeps that table as raw HTML to prevent broken formatting.

![HTML to Markdown Converter for LLMs guide section on QuestLoops with the "How to convert HTML to Markdown for an LLM"...](screenshots/page-guide.png)
*Figure 3: Help text further down the HTML to Markdown Converter for LLMs page (highlighted: the "How to convert HTML to Markdown for an LLM" heading).*

## Ways to Convert HTML to Markdown for RAG and llms.txt

Clean text conversion plays a critical role in retrieval-augmented generation (RAG) pipelines and site documentation standards.

### Preparing Text for RAG Chunking
When building a RAG knowledge base, converting raw web pages to Markdown before chunking improves vector search accuracy. Markdown headings provide natural breakpoint locations for splitting documents. Each text chunk retains its heading context, and tables stay readable as organized rows rather than disorganized strings of text. Removing site chrome like footers prevents recurring menu items from matching user search queries.

### Creating Files for the llms.txt Standard
The `llms.txt` specification (version 2.1) suggests that websites host a Markdown summary file at `/llms.txt` to help AI models digest site structure. The standard recommends serving Markdown copies of key pages at corresponding `.md` endpoints and referencing them using `rel="alternate" type="text/markdown"` tags. You can use this online converter to build those `.md` page copies quickly.

### Programmatic Alternatives for Developers
If you process large quantities of web pages inside automated workflows, you can use standalone code libraries instead of a manual browser converter:
- **JavaScript**: The web tool relies on Turndown with the GitHub-flavoured Markdown plugin, which is standard for Node.js scraping scripts.
- **Python**: Developers frequently use open-source packages such as `markdownify` or Microsoft's `markitdown` to clean HTML strings within data pipelines.
- **Exported Pages**: If your content originates from private workspaces, you can also use dedicated solutions like a [Notion to Word Converter for Private Pages](https://questloops.com/notion-to-word/) to export structured docs before cleaning.

## Frequently Asked Questions

### Why did my HTML table stay as HTML instead of Markdown?
Markdown table syntax requires a clear header row separated by dashes. If your source HTML table does not tag its top row as a header using `<th>` elements, the converter keeps the table in raw HTML format to avoid destroying the structural alignment.

### Can I paste a URL directly into the tool?
No. The converter processes raw HTML code or uploaded `.html` files directly in your browser. To convert a live web page, open the site, view its page source using **Ctrl+U** or **Cmd+Option+U**, copy the HTML text, and paste it into the converter.

### Does the converter upload my files to a server?
No. All conversion operations run locally inside your web browser using JavaScript. No raw HTML, uploaded files, or converted text are ever transmitted to external servers.

### What happens to relative links in the output?
Relative URLs such as `/pricing` or `/docs/start` remain relative after conversion. If your AI model needs to follow those links from an external context, you should prepend the base domain name to those links after converting.

## Next Steps for Clean LLM Prompts

Sending raw HTML code to language models consumes valuable token allowances and introduces irrelevant webpage chrome into your AI conversations.

To clean your web content, open your target web page, press **Ctrl+U** to copy its page source, and paste the code into the HTML to Markdown Converter for LLMs. Test your converted text in ChatGPT or Claude to verify how much prompt space and context capacity you save on your next project.
