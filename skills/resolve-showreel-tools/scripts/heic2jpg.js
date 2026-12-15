// osascript -l JavaScript heic2jpg.js <in.heic> <out.jpg> [maxPx]
// Decodes with ImageIO and applies the stored orientation (HEIF irot/EXIF), unlike `sips -s format`.
ObjC.import('ImageIO'); ObjC.import('Foundation');
function run(argv) {
  const src = $.CGImageSourceCreateWithURL($.NSURL.fileURLWithPath(argv[0]), null);
  if (!src) return 'fail: open';
  const max = argv[2] ? parseInt(argv[2]) : 4096;
  const T = $.NSNumber.numberWithBool(true);
  const opts = $.NSDictionary.dictionaryWithObjectsForKeys(
    $([T, T, $.NSNumber.numberWithInt(max)]),
    $(['kCGImageSourceCreateThumbnailFromImageAlways', 'kCGImageSourceCreateThumbnailWithTransform', 'kCGImageSourceThumbnailMaxPixelSize']));
  const img = $.CGImageSourceCreateThumbnailAtIndex(src, 0, opts);
  if (!img) return 'fail: decode';
  const dst = $.CGImageDestinationCreateWithURL($.NSURL.fileURLWithPath(argv[1]), $('public.jpeg'), 1, null);
  if (!dst) return 'fail: dest';
  const q = $.NSDictionary.dictionaryWithObjectForKey($.NSNumber.numberWithDouble(0.92), $('kCGImageDestinationLossyCompressionQuality'));
  $.CGImageDestinationAddImage(dst, img, q);
  return $.CGImageDestinationFinalize(dst) ? 'ok' : 'fail: write';
}
