#!/usr/bin/env bash

BASE="app/static/images"

mkdir -p "$BASE/categories" "$BASE/products"

download() {
    local dest="$BASE/$1"
    shift

    if [ -s "$dest" ]; then
        echo "SKIP $dest"
        return 0
    fi

    local tmp
    tmp=$(mktemp -d) || return 1

    for url in "$@"; do
        if curl -fL --connect-timeout 10 --max-time 30 \
            "$url" -o "$tmp/image" &&
            sips -s format jpeg -Z 800 \
            "$tmp/image" --out "$tmp/image.jpg" >/dev/null 2>&1
        then
            mv "$tmp/image.jpg" "$dest"
            rm -rf "$tmp"
            echo "OK   $dest"
            return 0
        fi
    done

    rm -rf "$tmp"
    echo "FAIL $dest"
    return 1
}

# Toys
download "categories/toys.jpg" \
    "https://image.chewy.com/catalog/general/images/pacific-pups-rescue-rope-chew-dog-toy-variety-pack-18-count/img-334789._AC_SS744_V1_.jpg" \
    "https://tm-prd-cdn.themarket.co.nz/resizer/view?b=productimages&h=1080&key=d1b85437141480b4eeda4e97abbf46fe&w=1080"

# Beds
download "categories/beds.jpg" \
    "https://images.dyrekassen.no/cca2d368-f12c-4233-9fa3-b5de6ec19cd9?auto=format&f=webp&q=80&w=1050" \
    "https://tr.hengyellc.com/hengyellc/2022/10/10/dm6a4085.png"

# Feather Wand
download "products/cat-001.jpg" \
    "https://supertails.com/cdn/shop/products/Frame1_16_1-339985.png?v=1696522584" \
    "https://images.truffaut.com/media/catalog/product/6/2/62878380837373.11629803.jpg?image-type=image&store=fr"

echo ""
echo "Finished."