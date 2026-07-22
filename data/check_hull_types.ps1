$uri = "https://rr3d63yhaq-dsn.algolia.net/1/indexes/wp_posts_sailboat/query?x-algolia-agent=Algolia%20for%20JavaScript%20(4.13.0)%3B%20Browser"
$headers = @{
  "Accept"="*/*"
  "Origin"="null"
  "x-algolia-api-key"="96f9765c6b9d7c0587cca6d57a862b3d"
  "x-algolia-application-id"="RR3D63YHAQ"
}

# Search for known catamaran models to see what hull_type value they use
$body = '{"query":"lagoon 440","hitsPerPage":"5","attributesToRetrieve":["post_title","hull_type","loa","post_type"]}'
$r = Invoke-WebRequest -UseBasicParsing -Uri $uri -Method "POST" -Headers $headers -ContentType "application/x-www-form-urlencoded" -Body $body
$json = $r.Content | ConvertFrom-Json
Write-Host "=== Search: lagoon 440 ==="
$json.hits | ForEach-Object { Write-Host "  $($_.post_title) | hull_type=$($_.hull_type) | loa=$($_.loa) | type=$($_.post_type)" }

$body2 = '{"query":"catamaran","hitsPerPage":"5","facets":["hull_type"]}'
$r2 = Invoke-WebRequest -UseBasicParsing -Uri $uri -Method "POST" -Headers $headers -ContentType "application/x-www-form-urlencoded" -Body $body2
$json2 = $r2.Content | ConvertFrom-Json
Write-Host "`n=== Facet counts for hull_type ==="
$json2.facets.hull_type.PSObject.Properties | ForEach-Object { Write-Host "  $($_.Name): $($_.Value)" }
