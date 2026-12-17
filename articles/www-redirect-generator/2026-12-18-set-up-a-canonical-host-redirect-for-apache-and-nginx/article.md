---
title: "Set Up a Canonical Host Redirect for Apache and Nginx"
subtitle: "A step-by-step workflow to route domain variations and force HTTPS in a single clean hop."
description: "Configure a canonical host redirect on Apache or Nginx. Force HTTPS and combine domain variations in one hop with this free rule generator."
tags: ["web development", "apache", "nginx", "seo", "redirects"]
tool: "Redirect www To Non www"
tool_url: "https://denwix.com/www-redirect-generator/"
angle: "workflow guide: where this tool fits in a bigger task"
focus_keyword: "canonical host redirect"
yoast: "{'ok': True, 'focus_keyphrase': 'canonical host redirect', 'density': 0.61, 'uses': 9, 'checks': {'keyphrase_in_title': True, 'keyphrase_in_meta': True, 'keyphrase_in_first_paragraph': True, 'keyphrase_in_2plus_subheadings': True, 'density_ok': True, 'meta_length_ok': True}, 'gaps': [], 'warnings': []}"
generated_at: "2026-12-17T20:16:49+00:00"
words: "1559"
platform: "tumblr"
variant_of: "articles/www-redirect-generator/2026-12-16-how-to-redirect-www-to-non-www-a-quick-setup-checklist"
model: "gemini-3.8-flash"
links: "{'kept': [{'anchor': 'Redirect www To Non www', 'url': 'https://denwix.com/www-redirect-generator/'}, {'anchor': '.htaccess Redirect Generator', 'url': 'https://denwix.com/htaccess-redirect-generator/'}], 'removed': [{'anchor': '', 'url': 'http://example.com`,', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'http://www.example.com`,', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://example.com`,', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://www.example.com`.', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'http://www.example.com`', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://www.example.com`,', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://example.com`.', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'http://www.example.com', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://www.example.com', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://example.com', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'http://www.example.com', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://example.com', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://`,', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'http://example.com`', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'http://www.example.com`', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://example.com`', 'reason': 'bare non-Denwix URL'}, {'anchor': '', 'url': 'https://www.example.com`', 'reason': 'bare non-Denwix URL'}]}"
screenshots: ["{'file': 'tool-interface.png', 'alt': 'Redirect www To Non www tool interface on Denwix with main tool area and the input box highlighted'}", "{'file': 'tool-panel.png', 'alt': 'Redirect www To Non www working area on Denwix with the input box highlighted'}", "{'file': 'page-guide.png', 'alt': 'Redirect www To Non www guide section on Denwix with the \"How the www and Non-www Redirect Generator Works, Step...\"...'}", "{'file': 'full-page.png', 'alt': 'Redirect www To Non www on Denwix: full page view including the tool and its guide'}"]
---

# Set Up a Canonical Host Redirect for Apache and Nginx

*A step-by-step workflow to route domain variations and force HTTPS in a single clean hop.*

Why does your web server answer on four different URLs when you only built one website? When a domain goes live, visitors and bots can reach it through plain HTTP or encrypted HTTPS, with the `www` prefix or across a naked domain name. Without an explicit server instruction, a proper canonical host redirect is missing, leaving those four entry points to run independently while displaying identical content.

Leaving those variations unattended creates immediate friction in your production workflow. Search engine crawlers must guess which version to index, analytics platforms split visitor metrics across separate properties, and browsers store authentication cookies across fractured boundaries. Setting up a canonical host redirect early in your deployment pipeline ensures all traffic converges on a single destination from day one.

Taking control of this behavior requires updating your web server configuration so that host and scheme adjustments occur simultaneously. Rather than letting traffic bounce across multiple intermediate locations, a well-formed rule sends any non-canonical request straight to the preferred HTTPS destination.

**Key takeaways**
- A canonical host redirect consolidates four distinct domain variations into one authoritative target.
- Forcing HTTPS and settling the `www` choice in the same hop prevents slow redirect chains and browser warnings.
- Apache implements these instructions using an `.htaccess` block, while Nginx handles them with two separate server blocks.
- Verifying all four entry variations after making a dated backup ensures your site stays stable and visible.

## Why Your Site Setup Needs a Canonical Host Redirect

Every standard website deployment introduces four potential entry points to the exact same web pages. These addresses comprise ` ` ` and ` Because modern web browsers and automated crawlers evaluate every protocol and hostname strictly, each combination represents a technically separate address.

Search engines discover these multiple versions and recognize that they publish identical material. When webmasters do not declare a definitive winner, search algorithms independently pick which version to rank, which might not align with your branding or technical requirements. At the same time, inbound links from external sites accumulate against whichever string someone happened to copy, dividing authority across two domains.

Internal metrics encounter similar complications. Analytics tools treat traffic across the naked host and the `www` subdomain as distinct sources, distorting reporting numbers. Cookies set on one host cannot be read on another, causing unexpected session logouts. Implementing a canonical host redirect early eliminates these problems by enforcing a single, permanent standard across the entire platform.

Technical infrastructure also influences this decision. Under standard DNS specifications, a bare domain cannot support a CNAME record at the zone apex. If your infrastructure relies on a content delivery network and your DNS provider lacks apex flattening workarounds, routing traffic to the `www` version is necessary to point your host smoothly.

## Why Combining HTTPS and Host Selection Matters

The most common mistake in server configuration involves addressing protocols and hostnames through separate redirect rules. An administrator might implement one block to force HTTPS encryption and a completely independent block to manage the `www` prefix. While this approach appears logical on paper, it degrades performance.

When a visitor enters ` on a site that prefers non-www HTTPS, two sequential rules fire. The user is first forwarded to ` followed immediately by a second forwarding step to ` This setup forces mobile devices and remote clients to complete two full round-trips before receiving page data.

```
Unoptimized Two-Hop Pattern:
  -->    -->  

Optimized Single-Hop Pattern:
  -------------------------------->  
```

Redirect chains trigger warnings during site audits and slow page loading down noticeably. In worse cases, misaligned configurations trigger loops that display an `ERR_TOO_MANY_REDIRECTS` browser error. By generating rules through the [Redirect www To Non www](https://denwix.com/www-redirect-generator/) tool, you can resolve the host and scheme simultaneously so that every address lands on the winner in one hop.

![Redirect www To Non www tool interface on Denwix with main tool area and the input box highlighted](screenshots/tool-interface.png)
*Figure 1: First view of the Redirect www To Non www page on Denwix.*

## Generating Your Canonical Host Redirect with Denwix

Creating an efficient canonical host redirect is straightforward when you use a specialized generator that understands both protocol and hostname directives. The generator removes the guesswork from syntax formatting, producing ready-to-use snippets for production environments.

The tool interface focuses on three core configuration inputs:

1. **Type your domain**: Enter only the bare domain name, such as `example.com`. Exclude ` leading `www` identifiers, slashes, or directory paths.
2. **Pick the winner**: Decide whether the naked domain or the `www` host should serve as the canonical address. The chosen version will answer all requests, while the other host will redirect traffic permanently.
3. **Choose your server**: Select either Apache or Nginx depending on your hosting environment. Apache generates an `.htaccess` block, whereas Nginx produces two standalone server blocks.

![Redirect www To Non www working area on Denwix with the input box highlighted](screenshots/tool-panel.png)
*Figure 2: Close-up of the Redirect www To Non www controls.*

Once configured, the system produces the required directives along with comments explaining how each of the four possible URL combinations is handled. The code combines protocol upgrading with domain normalization, ensuring that no request travels through more than a single hop.

| Input Setting | Apache Output Format | Nginx Output Format | Primary Function |
| :--- | :--- | :--- | :--- | 
| Naked Domain Winner | `.htaccess` mod_rewrite block | Two `server` blocks | Routes www and HTTP to non-www HTTPS |
| `www` Host Winner | `.htaccess` mod_rewrite block | Two `server` blocks | Routes naked and HTTP to www HTTPS |
| Bare Domain Entry | Evaluated domain condition | `server_name` directive | Identifies host boundary without paths |

## Applying Rules to Apache and Nginx Servers

Deploying your rules requires placing the directives in the correct location on your server. Before touching any active server files, always make a dated backup copy of your configuration. A single syntax error or misplaced bracket can take an entire website offline, making recovery stressful if no rollback copy exists.

For Apache installations, open the `.htaccess` file located in the site root directory. Paste the generated rewrite block at the top of the file, above any existing application-specific rewrites. Apache relies on the `mod_rewrite` module to parse these conditions, directing traffic using standard 301 responses. If you also need to manage regular page-level forwarding paths alongside your host setup, you can pair this with the [.htaccess Redirect Generator](https://denwix.com/htaccess-redirect-generator/) to keep your directory rules organized.

For Nginx setups, the generator provides two distinct server blocks designed for a single-tier server architecture. The first block catches traffic directed at non-canonical hosts and insecure connections, instantly returning a 301 redirect to the primary HTTPS URL. The second block listens specifically for the canonical hostname over port 443 to serve application assets.

Once you place the snippet into your Nginx configuration file, test the syntax and reload the server daemon. Because Nginx parses rules directly into memory during boot, verifying code precision before reloading prevents active service interruptions.

## Verifying That All Four Variations Resolve in One Hop

After applying your changes, you must test the live responses across every entry variation. Never assume that testing just the homepage in your daily browser confirms that the setup is working. Browsers frequently cache previous redirects, which can mask configuration errors from your view.

![Redirect www To Non www guide section on Denwix with the "How the www and Non-www Redirect Generator Works, Step..."...](screenshots/page-guide.png)
*Figure 3: Help text further down the Redirect www To Non www page.*

Manually test or script checks against all four potential URLs to verify that the canonical host redirect operates as planned:

1. Plain HTTP without www (`)
2. Plain HTTP with www (`)
3. Secure HTTPS without www (``)
4. Secure HTTPS with www (``)

Each non-canonical URL should return an HTTP 301 response pointing directly to the chosen canonical address. None of the four test addresses should display an intermediate redirect, and none should produce a loop. Once all four variations point cleanly to the winner in a single leap, your server configuration is complete and stable.

## Frequently Asked Questions

### Does search ranking favor www or non-www?

Search engines treat both options equally. Neither version holds an inherent search engine ranking advantage over the other. The essential requirement is to select one consistent host, apply it universally, and redirect the alternate host to avoid duplicate content penalties.

### Why should the canonical host redirect happen in a single hop?

A single-hop redirect resolves the protocol and hostname at the same time. If a server uses two redirects in sequence, visitors must make two round-trips over the network before the browser can render content. This causes extra latency on mobile networks and can generate redirect chain errors during site audits.

### What happens if I make a typo in the server configuration file?

A syntax error in an Apache `.htaccess` file or an Nginx server configuration can trigger 500-level server errors or cause the server to fail to reload entirely. Keeping a dated backup copy of the working file before pasting new directives allows you to restore functionality immediately if an issue arises.

### When should I choose the www version over the naked domain?

Choosing the `www` hostname is beneficial if you route traffic through a content delivery network and your DNS provider does not support CNAME records at the naked domain apex. Original DNS standards prevent CNAME records on the bare domain, making the `www` host easier to configure on legacy DNS setups.

## Final Thoughts

Managing how your server handles hostnames and protocols is an essential early step when launching or migrating a website. Leaving addresses split between insecure paths and competing subdomains hurts performance, divides analytics, and complicates search engine indexing. By generating clean server blocks and testing every variation, you guarantee that visitors and automated crawlers land on the correct page without delays.
