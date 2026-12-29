---
layout: page
title: Tags
permalink: /tags/
section: blog
---

# Tags

{% assign sorted_tags = site.tags | sort %}{% assign seen = '|' %}
{% for tag in sorted_tags %}{% assign slug = tag[0] | slugify %}{% assign mark = '|' | append: slug | append: '|' %}{% if seen contains mark %}{% continue %}{% endif %}{% assign seen = seen | append: slug | append: '|' %}{% assign posts = tag[1] %}{% for other in sorted_tags %}{% assign s = other[0] | slugify %}{% if s == slug and other[0] != tag[0] %}{% assign posts = posts | concat: other[1] %}{% endif %}{% endfor %}{% assign posts = posts | uniq | sort: 'date' | reverse %}
<h2 class="tag-name" id="{{ slug }}">{{ tag[0] }}</h2>
<ul class="archive">
{% for post in posts %}<li><time class="post-date" datetime="{{ post.date | date: '%Y-%m-%d' }}">{{ post.date | date: "%B %-d, %Y" }}</time> <a href="{{ post.url | relative_url }}">{{ post.title }}</a></li>
{% endfor %}</ul>
{% endfor %}
