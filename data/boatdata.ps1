

$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$session.UserAgent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36 Edg/145.0.0.0"

$uri = "https://rr3d63yhaq-dsn.algolia.net/1/indexes/wp_posts_sailboat/query?x-algolia-agent=Algolia%20for%20JavaScript%20(4.13.0)%3B%20Browser"
$headers = @{
  "Accept"="*/*"
  "Accept-Encoding"="gzip, deflate, br, zstd"
  "Accept-Language"="en-US,en;q=0.9"
  "Origin"="null"
  "Sec-Fetch-Dest"="empty"
  "Sec-Fetch-Mode"="cors"
  "Sec-Fetch-Site"="cross-site"
  "sec-ch-ua"="`"Not:A-Brand`";v=`"99`", `"Microsoft Edge`";v=`"145`", `"Chromium`";v=`"145`""
  "sec-ch-ua-mobile"="?0"
  "sec-ch-ua-platform"="`"Windows`""
  "x-algolia-api-key"="96f9765c6b9d7c0587cca6d57a862b3d"
  "x-algolia-application-id"="RR3D63YHAQ"
}


# Create an array to hold all boats
$allBoats = @()

For ($page = 0; $page -le 9; $page++) {
  $body = "{`"query`":`"`",`"page`":$page,`"hitsPerPage`":`"100`",`"facetFilters`":[[`"hull_type:mono`"]],`"filters`":`" loa >= 35 AND loa <= 52 AND first_built >= 1985 `"}"
  $outfile = "data\sailboats_mono_page_$page.json"
  $response = Invoke-WebRequest -UseBasicParsing -Uri $uri `
    -Method "POST" `
    -WebSession $session `
    -Headers $headers `
    -ContentType "application/x-www-form-urlencoded" `
    -Body $body
  $response.Content | Out-File -Encoding utf8 $outfile
  Write-Host "Downloaded page $page to $outfile"

  # Parse the JSON and add hits to the master list
  $json = $response.Content | ConvertFrom-Json
  if ($json.hits) {
    $allBoats += $json.hits
  }
}

# Output the master list to a single JSON file
$allBoats | ConvertTo-Json -Depth 10 | Out-File -Encoding utf8 data\boatdata.json
Write-Host "Master list written to data\boatdata.json ($($allBoats.Count) boats)"
