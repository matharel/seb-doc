+++
title = '{{ replace .File.ContentBaseName "-" " " | title }}'
linkTitle = '{{ replace .File.ContentBaseName "-" " " | title }}'
date = {{ .Date }}
draft = true
breadcrumb = false
menu = false
TOC = false
# ne pas copier les fichiers du bundle dans `public`:
[build]
  publishResources = false
+++
