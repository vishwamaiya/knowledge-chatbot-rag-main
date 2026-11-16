// knm-managed: v1 version: 1
// Approved screen modules. Add a line here when a screen is added: CODE: './screens/<side>/<name>.js?v=1'
export const SCREENS = {
  S01: './screens/admin/create-deployment.js?v=1',
  S02: './screens/admin/deployment-created.js?v=1',
  S03: './screens/admin/upload-documents.js?v=1',
  S04: './screens/admin/embed-widget.js?v=1',
  S05: './screens/widget/widget-open.js?v=1',
  S06: './screens/widget/widget-chat.js?v=1',
  S07: './screens/widget/widget-unknown.js?v=1',
};

export async function loadScreen(code) {
  const path = SCREENS[code];
  if (!path) throw new Error(`Unknown screen code: ${code}`);
  return import(path);
}
