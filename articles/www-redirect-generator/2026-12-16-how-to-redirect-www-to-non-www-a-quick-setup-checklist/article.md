---
title: "How to Redirect www to Non www: A Quick Setup Checklist"
subtitle: "A step-by-step checklist to consolidate website URLs and force HTTPS in a single server redirect."
description: "Learn how to redirect www to non www cleanly. Follow this practical checklist to configure single-hop server rules for Apache and Nginx."
tags: ["web development", "redirects", "apache", "nginx", "seo"]
tool: "Redirect www To Non www"
tool_url: "https://denwix.com/www-redirect-generator/"
angle: "quick checklist for getting good results"
focus_keyword: "redirect www to non www"
yoast: "{'ok': True, 'focus_keyphrase': 'redirect www to non www', 'density': 0.36, 'uses': 5, 'checks': {'keyphrase_in_title': True, 'keyphrase_in_meta': True, 'keyphrase_in_first_paragraph': True, 'keyphrase_in_2plus_subheadings': True, 'density_ok': True, 'meta_length_ok': True}, 'gaps': [], 'warnings': []}"
generated_at: "2026-12-16T10:00:48+00:00"
words: "1488"
model: "gemini-3.5-flash"
---

# How to Redirect www to Non www: A Quick Setup Checklist

*A step-by-step checklist to consolidate website URLs and force HTTPS in a single server redirect.*

A website that answers on multiple domain variations risks splitting analytics data, dropping browser cookies, and diluting search engine rankings across duplicate pages. When site owners attempt to solve this issue, configuring server directives to **redirect www to non www** can easily create redirect loops or multi-hop chains if the protocol and host updates are handled separately.

Most websites naturally answer on four distinct addresses: ` ` ` and ` Because search engines treat these as separate URLs containing identical content, they may arbitrarily index a version you did not intend to prioritize. Furthermore, external links accumulating against different hostnames weaken your overall domain authority.

Standardizing your traffic requires forcing both HTTPS encryption and your preferred host structure at the exact same time. Using the free online tool [Redirect www To Non www](https://denwix.com/www-redirect-generator/) by Denwix, you can generate clean server rules for Apache or Nginx that resolve all incoming requests in a single hop.

**Key takeaways**
- Consolidating your website onto one canonical host prevents duplicate content indexing, fragmented backlink value, and cookie sharing issues.
- Combining HTTPS upgrades and host redirection into a single rule eliminates multi-hop redirect chains and prevents `ERR_TOO_MANY_REDIRECTS` errors.
- Always create a dated backup of your web server configuration file before applying any new rewrite rules.
- Verify your setup after deployment by testing all four URL variations to ensure they land on the canonical destination in one hop.

## Why One Canonical Host Must Win

When a web server serves the exact same content across four different URLs, technical conflicts inevitably arise. Visitors who log in on ` may find themselves logged out if they navigate to ` because browser cookies set on one host variant are not automatically readable on another. Additionally, web analytics tools will track page views separately for each address, skewing your traffic reports.

Search engines encounter the same duplication. When crawling your site, search bots discover identical pages on both the `www` and naked domain versions. Rather than ranking both, search algorithms select a single canonical version based on their own criteria, which might not align with your brand preference. Deciding on one winning host and forwarding all traffic to it eliminates this ambiguity permanently.

Selecting between the naked domain and the `www` subdomain is largely a matter of personal preference, but DNS architecture can play a role. Under original DNS specifications, a root domain (the apex) cannot contain a CNAME record. If your website uses a Content Delivery Network (CDN) and your DNS provider does not offer CNAME flattening or root alias records, selecting `www` as your winner is technically required. If your provider supports apex alias records, either option works equally well.

![Redirect www To Non www tool interface on Denwix with main tool area and the input box highlighted](screenshots/tool-interface.png)
*Figure 1: Opening screen of the Denwix Redirect www To Non www (highlighted: main tool area, the input box).*

## The Problem with Two-Hop Redirect Chains

A common mistake when configuring server redirects is applying two separate rules in sequence. The first rule forces HTTP requests to upgrade to HTTPS, while the second rule strips or adds the `www` prefix.

When a user requests ` under a dual-rule setup, their browser is first redirected to ` Upon reaching that address, the second rule fires and redirects them again to ` This creates a two-hop redirect chain requiring two full network round-trips before the browser can begin loading the actual webpage.

On slow mobile networks, these extra round-trips introduce noticeable latency. Performance audits will flag redirect chains as speed bottlenecks, and misconfigured rule order can trigger infinite redirect loops resulting in `ERR_TOO_MANY_REDIRECTS` browser errors. A properly written rule combines protocol forcing and host selection so that any request lands on the winning URL in exactly one hop.

## Pre-Flight Checklist Before Modifying Configuration Files

Modifying web server configuration files carries inherent risk. A single syntax error or invalid directive in a server control file can take an entire website offline instantly.

Before generating and applying your rules, work through this basic safety checklist:

1. **Identify your server architecture:** Determine whether your environment uses Apache (which uses `.htaccess` rewrite blocks) or Nginx (which relies on `server` configuration blocks).
2. **Locate your configuration file:** Ensure you have file system access via SSH, FTP, or your hosting control panel to edit the appropriate file.
3. **Create a dated backup:** Save a local copy of your existing configuration file (e.g., `.htaccess_backup_2026_12_06`) before pasting any new lines. If an error occurs, you can immediately restore the backup file.
4. **Check secondary redirect rules:** If your site requires custom page-level rules, consider using an [.htaccess Redirect Generator](https://denwix.com/htaccess-redirect-generator/) alongside your canonical host rule to manage individual path changes cleanly.

![Redirect www To Non www working area on Denwix with the input box highlighted](screenshots/tool-panel.png)
*Figure 2: The Redirect www To Non www panel up close (highlighted: the input box).*

## Step-by-Step Guide to Redirect www to Non www

Generating optimized rules using the online generator requires only a few inputs. Follow these steps to build your server code:

1. **Enter your domain name:** Type only the bare domain into the input field (for example, `example.com`). Do not include protocol prefixes like ` subdomains like `www`, or trailing slashes and paths.
2. **Pick the winning host:** Choose whether your canonical URL will be the naked domain or the `www` host. The tool will configure rules to send all requests from the non-selected version to your chosen winner.
3. **Select your server environment:** Choose **Apache** or **Nginx**. For Apache, the tool outputs a `.htaccess` rewrite block using `mod_rewrite`. For Nginx, it generates two distinct `server` blocks designed for single-tier server setups.
4. **Copy the generated code:** Copy the rule output provided by the tool directly to your clipboard.

## Applying Rules to Redirect www to Non www Safely

Once you have generated your rule block, you must insert it into your web server configuration and verify its operation.

1. **Paste into configuration:** Open your active configuration file (`.htaccess` for Apache or the site block configuration for Nginx) and paste the code snippet at the top of the file or within the appropriate configuration section.
2. **Reload the web server:** Save your file. If using Nginx, test your syntax with `nginx -t` and reload the service. Apache automatically reads changes made to `.htaccess` upon the next request.
3. **Execute a four-point manual test:** Open a browser window or HTTP header checking tool and test each of the four possible URL entry methods:
   - `
   - `
   - `
   - `
4. **Confirm single-hop completion:** Verify that all four address entries load your canonical URL directly in a single HTTP 301 response without intermediate redirect hops.

![Redirect www To Non www guide section on Denwix with the "How the www and Non-www Redirect Generator Works, Step..."...](screenshots/page-guide.png)
*Figure 3: The how-to part of the Redirect www To Non www page (highlighted: the "How the www and Non-www Redirect Generator Works, Step..." heading).*

## Canonical Host Redirect Rules Summary

The table below outlines how the generated single-hop rule handles each incoming URL scenario when configuring the non-`www` variant as your canonical host.

| Original Request URL | Canonical Target | Response Code | Redirect Hops | Outcome |
| :--- | :--- | :--- | :--- | :--- |
| ` | ` | 301 Moved Permanently | 1 Hop | Forces HTTPS encryption directly on naked domain |
| ` | ` | 200 OK | 0 Hops | Serves page directly without redirection |
| ` | ` | 301 Moved Permanently | 1 Hop | Forces HTTPS and strips `www` in a single rule |
| ` | ` | 301 Moved Permanently | 1 Hop | Strips `www` while preserving HTTPS scheme |

## Frequently Asked Questions

### What happens if I make a syntax mistake in my server configuration file?
A syntax mistake in an Apache `.htaccess` file or Nginx server block can cause an immediate server error, making your site inaccessible to visitors. If this occurs, immediately overwrite the modified file with the dated backup copy you saved prior to editing, then reload your server settings.

### Should I select www or non-www as my canonical host?
Both choices perform equally well for search engine optimization and user navigation. However, if your DNS provider does not support root domain alias records (CNAME flattening at the apex), you should choose `www`. Otherwise, pick whichever format fits your brand and maintain that choice permanently.

### Why is a single-hop redirect better than two separate redirect rules?
Combining protocol upgrades and host redirection into a single rule reduces network latency by eliminating extra HTTP round-trips. It also avoids redirect chains that slow down page loads, trigger speed audit warnings, or cause `ERR_TOO_MANY_REDIRECTS` browser loops.

### Does the generator upload my server files or domain data?
No. The generator operates entirely in your web browser with no file uploads or external data collection required. You simply type your bare domain name to create the configuration snippet locally.

## Final Thoughts

Establishing a single canonical host is one of the most effective steps you can take to streamline site architecture, preserve backlink equity, and deliver consistent user sessions. By leveraging the free generator at [Redirect www To Non www](https://denwix.com/www-redirect-generator/), you can implement clean, single-hop rules for Apache or Nginx in minutes. Always back up your configuration files first, paste the generated code, and test all four URL entry points to guarantee a flawless setup.
