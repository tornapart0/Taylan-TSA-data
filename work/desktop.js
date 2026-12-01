ObjC.import('AppKit');
ObjC.import('CoreGraphics');
ObjC.import('ApplicationServices');
ObjC.import('PDFKit');

function run(args) {
  const [operation, first, second, third] = args;
  if (operation === 'pdf') {
    const file = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(first));
    if (!file || file.isNil()) throw Error('Unable to read PDF');
    const pages = [];
    for (let i = 0; i < Number(file.pageCount); i++) {
      pages.push(ObjC.unwrap(file.pageAtIndex(i).string) || '');
    }
    return JSON.stringify(pages);
  }

  const app = ObjC.unwrap($.NSWorkspace.sharedWorkspace.frontmostApplication.bundleIdentifier);
  if (operation === 'front') return app || '';
  if (app !== first) throw Error('The foreground app changed. No input was sent.');
  if (!$.AXIsProcessTrusted()) throw Error('Enable Accessibility for your terminal in System Settings.');
  if (operation === 'key') {
    for (const down of [true, false]) {
      $.CGEventPost(0, $.CGEventCreateKeyboardEvent(null, Number(second), down));
    }
    return;
  }

  const size = $.NSScreen.screens.objectAtIndex(0).frame.size;
  const point = $.CGPointMake(size.width * Number(second) / 1000, size.height * Number(third) / 1000);
  for (const type of [1, 2]) {
    $.CGEventPost(0, $.CGEventCreateMouseEvent(null, type, point, 0));
  }
}
