---
layout: page
title: Archive
permalink: /archive/
section: blog
---

# Archive

{% assign years = site.posts | group_by_exp: "post", "post.date | date: '%Y'" %}
{% for year in years %}
<h2 id="y{{ year.name }}">{{ year.name }}</h2>
<ul class="archive by-year">
{% for post in year.items %}<li><time class="post-date" datetime="{{ post.date | date: '%Y-%m-%d' }}">{{ post.date | date: "%B %-d" }}</time> <a href="{{ post.url | relative_url }}">{{ post.title }}</a></li>
{% endfor %}</ul>
{% endfor %}
