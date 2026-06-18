git init
git remote add origin https://github.com/shubhamrangdal2001-hash/northwind-support-copilot-Week-15.git
git checkout -b main
$files = Get-ChildItem -Recurse -File
foreach ($f in $files) {
  git add $f.FullName
  git commit -m "Add $($f.Name)"
}
git push -u origin main
