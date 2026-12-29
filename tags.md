---
layout: page
title: Tags
permalink: /tags/
section: blog
---

# Topics
{: #tags}

{% include topic-rows.html %}
<nav id="all-topics" aria-label="All topics">
<ul class="counts topic-index">
{% for row in topic_rows %}{% assign t = row | split: '|' %}<li><a class="topic" href="#{{ t[1] }}">{{ t[2] }}</a> <span>{{ t[3] }}</span></li>
{% endfor %}</ul>
</nav>
{% for row in topic_rows %}{% assign t = row | split: '|' %}{% assign posts = '' | split: '' %}{% for tag in site.tags %}{% assign s = tag[0] | slugify %}{% if s == t[1] %}{% assign posts = posts | concat: tag[1] %}{% endif %}{% endfor %}{% assign posts = posts | uniq | sort: 'date' | reverse %}
<div class="tag-head"><h2 class="tag-name" id="{{ t[1] }}">{{ t[2] }}</h2> <a href="#all-topics">↑ All topics</a></div>
<ul class="archive">
{% for post in posts %}<li><time class="post-date" datetime="{{ post.date | date: '%Y-%m-%d' }}">{{ post.date | date: "%B %-d, %Y" }}</time> <a href="{{ post.url | relative_url }}">{{ post.title }}</a></li>
{% endfor %}</ul>
{% endfor %}
