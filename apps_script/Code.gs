// Google Apps Script: script.google.com -> Nowy projekt -> wklej -> Wdróż -> Aplikacja internetowa
// (Wykonaj jako: Ja, Dostęp: Każdy). URL wdrożenia -> GDOCS_WEBHOOK_URL.
// Właściwości skryptu: SECRET (to samo co GDOCS_SECRET), opcjonalnie FOLDER_ID.
function doPost(e) {
  const d = JSON.parse(e.postData.contents);
  const props = PropertiesService.getScriptProperties();
  if (d.secret !== props.getProperty('SECRET')) return out({ error: 'unauthorized' });

  const doc = DocumentApp.create('PoE — ' + d.title);
  const body = doc.getBody();
  body.appendParagraph(d.title).setHeading(DocumentApp.ParagraphHeading.TITLE);
  body.appendParagraph(d.url).setLinkUrl(d.url);
  (d.summary || '').split('\n').forEach(line => {
    if (line.startsWith('## ')) body.appendParagraph(line.slice(3)).setHeading(DocumentApp.ParagraphHeading.HEADING2);
    else if (line.startsWith('### ')) body.appendParagraph(line.slice(4)).setHeading(DocumentApp.ParagraphHeading.HEADING3);
    else if (/^\s*[-*] /.test(line)) body.appendListItem(line.replace(/^\s*[-*] /, '').replace(/\*\*/g, ''));
    else if (line.trim()) body.appendParagraph(line.replace(/\*\*/g, ''));
  });
  body.appendPageBreak();
  body.appendParagraph('Transkrypcja').setHeading(DocumentApp.ParagraphHeading.HEADING2);
  body.appendParagraph(d.transcript || '');
  doc.saveAndClose();

  const folderId = props.getProperty('FOLDER_ID');
  if (folderId) DriveApp.getFileById(doc.getId()).moveTo(DriveApp.getFolderById(folderId));
  return out({ url: doc.getUrl() });
}

function out(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
