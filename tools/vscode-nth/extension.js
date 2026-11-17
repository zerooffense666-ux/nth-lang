// NTH VS Code / Cursor Extension Entry Point
const vscode = require('vscode');

function activate(context) {
    console.log('NTH Extension active.');

    context.subscriptions.push(
        vscode.commands.registerCommand('nth.compile', () => {
            const editor = vscode.window.activeTextEditor;
            if (!editor) return;
            const file = editor.document.fileName;
            const term = vscode.window.createTerminal('NTH Compiler');
            term.show();
            term.sendText(`nth "${file}"`);
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('nth.run', () => {
            const editor = vscode.window.activeTextEditor;
            if (!editor) return;
            const file = editor.document.fileName;
            const term = vscode.window.createTerminal('NTH Runner');
            term.show();
            term.sendText(`nth "${file}" -o /tmp/nth_out.bin && /tmp/nth_out.bin`);
        })
    );
}

function deactivate() {}

module.exports = {
    activate,
    deactivate
};
