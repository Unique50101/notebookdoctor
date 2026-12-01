const vscode = require("vscode");
const {execFile} = require("node:child_process");

exports.activate = context => {
  const output = vscode.window.createOutputChannel("Notebook Doctor");
  context.subscriptions.push(output, vscode.commands.registerCommand("nbdoc.check", async () => {
    const doc = vscode.window.activeNotebookEditor?.notebook;
    if (!doc || doc.uri.scheme !== "file" || !doc.uri.fsPath.endsWith(".ipynb")) {
      return vscode.window.showInformationMessage("Open a local .ipynb notebook first.");
    }
    if (doc.isDirty && !(await doc.save())) return;
    execFile("nbdoc", ["check", "--", doc.uri.fsPath], (error, stdout, stderr) => {
      output.clear();
      output.append(stdout + stderr);
      if (error) output.appendLine(error.message);
      output.show(true);
    });
  }));
};
