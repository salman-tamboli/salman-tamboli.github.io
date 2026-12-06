# Lavish Furniture & Interior — website

A static, single-page site. No build step: edit the files and publish.

Live path (GitHub Pages): `https://salman-tamboli.github.io/lavish-furniture/`

## Files

| Path | Purpose |
|---|---|
| `index.html` | All content, SEO meta tags, structured data |
| `assets/css/style.css` | Design system and layout |
| `assets/js/main.js` | Scroll-controlled video, animations, gallery, form |
| `assets/js/gsap.min.js`, `ScrollTrigger.min.js` | GSAP 3.12.5 (self-hosted) |
| `src/furniture3d.js` → `assets/js/furniture3d.min.js` | "Signature Pieces" 3D furniture drop (Three.js r187, bundled and lazy-loaded) |
| `assets/video/showroom-1080.mp4` | Walkthrough upscaled to 1920×1080 and sharpened, for desktop and tablet |
| `assets/video/showroom-portrait.mp4` | Centre crop at 720×1280, for phones held upright |
| `assets/img/` | WebP + AVIF stills taken from the walkthrough, OG image, favicon |
| `sitemap.xml`, `robots.txt` | SEO files |

## Placeholders to fill in

Search `index.html` for `EDIT:` to find each one.

1. **Opening hours.** Not verified. They currently read "To be updated". When the hours are confirmed, change the `<dl class="hours">` block. Then add `openingHoursSpecification` to the JSON-LD in `<head>`.
2. **Enquiry form endpoint.** Set `data-endpoint=""` on `<form id="enquiry-form">` to a form service URL, such as Formspree (`https://formspree.io/f/xxxx`), Web3Forms, Getform or your own API. The form sends `name`, `phone`, `email`, `requirement` and `message` as a POST of `FormData`, with `Accept: application/json`. While the endpoint is empty, the form shows a notice and never claims that a message was sent.
3. **Social links.** In the footer, the three icons use `href="#"` and `data-placeholder`. Swap in the real URLs and remove `data-placeholder`. Add the same URLs to `"sameAs"` in the JSON-LD.
4. **Brand story.** The welcome paragraph is generic. Replace it with the owner's own verified story.
5. **"Why choose" copy.** It is written as an invitation to see the furniture in person, not as claims. Add verified specifics if you have them, such as materials or custom work.
6. **Collection card destinations.** Every card opens the enquiry form with the requirement pre-selected. To link a card to its own page, change its `href` and remove `data-requirement`.
7. **Imagery.** Every image is a frame from the AI-generated walkthrough video, and the page labels it as a visualisation. When real product or showroom photographs are available, replace the images and remove the "visualisation" notes in the showroom section and the footer.
8. **Customer reviews.** Only the verified 4.7 rating from 14 reviews is shown. You can add individual reviews only if you copy them word for word from Google (see the comment in the Reviews section).
9. **Domain.** If the site moves to its own domain, update the canonical URL, the Open Graph URLs, the JSON-LD URLs, `sitemap.xml` and `robots.txt`.

## SEO notes

- Crawlers only read `robots.txt` at the root of a domain. While the site lives under `/lavish-furniture/`, add this line to the root `/robots.txt`:
  `Sitemap: https://salman-tamboli.github.io/lavish-furniture/sitemap.xml`
- The structured data (`FurnitureStore`) holds only verified Google Business Profile data: name, address, phone and map link. It leaves out hours, coordinates, social profiles and rating markup. Google does not show star rich results for self-published ratings on LocalBusiness pages.

## Re-encoding the video

To swap in a new walkthrough, run the commands below. They upscale with Lanczos, remove compression noise and apply contrast-adaptive sharpening. A keyframe every 8 frames, with no B-frames, keeps scrubbing smooth. For a source at 2K or 4K, skip the upscale and scale down to 1920×1080 instead.

```bash
ffmpeg -i input.mp4 -an -vf "hqdn3d=2:2:4:4,scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int,cas=0.5" -c:v libx264 -preset slower -crf 22 -g 8 -keyint_min 8 -bf 0 -sc_threshold 0 -pix_fmt yuv420p -profile:v high -tune film -movflags +faststart assets/video/showroom-1080.mp4
```

```bash
ffmpeg -i input.mp4 -an -vf "crop=ih*9/16:ih,hqdn3d=2:2:4:4,scale=720:1280:flags=lanczos+accurate_rnd+full_chroma_int,cas=0.5" -c:v libx264 -preset slower -crf 22 -g 8 -keyint_min 8 -bf 0 -sc_threshold 0 -pix_fmt yuv420p -profile:v high -tune film -movflags +faststart assets/video/showroom-portrait.mp4
```

If the new clip's timing differs, change `WINDOWS` and `CHAPTERS` near the top of `assets/js/main.js`. They decide when each headline appears.

## 3D "Signature Pieces" section

The sofa, queen bed, wardrobe and dressing table are modelled in code in `src/furniture3d.js`. There are no model files to download. Each piece drops in at a set point as the visitor scrolls (`THRESHOLDS`), and lifts back out when they scroll up. The bundle loads only when the visitor gets close to the section. Browsers without WebGL see `assets/img/pieces-fallback.webp` instead.

The pieces are illustrations, and the page labels them that way. To show the store's real products, replace the models with GLB files exported from the product photography or a 3D scan.

To rebuild after editing the source, run this from this folder (it needs `three` and `esbuild` installed through npm):

```bash
npx esbuild src/furniture3d.js --bundle --minify --format=esm --legal-comments=eof --outfile=assets/js/furniture3d.min.js
```
