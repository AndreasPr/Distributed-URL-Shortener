const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),ts=require('typescript');
const context={exports:{}};
vm.runInNewContext(ts.transpileModule(fs.readFileSync(require.resolve('../lib/workspace-settings.ts'),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText,context);
const {auditLabel,auditPerson,auditTarget,suggestSlug,validSlug,validInviteEmail}=context.exports;
test('workspace slug suggestions satisfy the server grammar when long enough',()=>{
 assert.equal(suggestSlug(' My Team / 2026 '),'my-team-2026');
 for(const value of ['abc','a-b-0','a'.repeat(100)]) assert.equal(validSlug(value),true);
 for(const value of ['ab','Aaa','a--b','-abc','abc-','a_b','a'.repeat(101),'équipe']) assert.equal(validSlug(value),false);
 assert.equal(validSlug(suggestSlug('a'.repeat(99)+' ! b')),true);
 assert.equal(suggestSlug('!!!'),'');
});
test('invitation email rules match the server',()=>{
 for(const value of ['a@b.test','A+B@domain.test']) assert.equal(validInviteEmail(value),true);
 for(const value of ['a@b','a b@c.test','@b.test','a@b..','x'.repeat(321)+'@b.test']) assert.equal(validInviteEmail(value), value==='a@b..');
});
test('audit labels preserve unknown actions and resolve target namespaces',()=>{
 for(const action of ['key.created','key.revoked','link.allowed','link.disabled','member.removed','member.role_changed','user.suspended','account.deleted']) assert.notEqual(auditLabel(action),action);
 assert.equal(auditLabel('future.action'),'future.action');
 const members=[{user_id:'abcdefgh-1234',display_name:'Owner',email:'owner@example.test'}];
 assert.equal(auditPerson('abcdefgh-1234',members),'Owner');
 assert.equal(auditPerson('missing-12345',members),'Unknown or former member (missing-)');
 assert.equal(auditPerson(null,members),'Unknown or former member');
 assert.equal(auditTarget('key.revoked','42',members),'API key 42');
 assert.equal(auditTarget('link.disabled','abc',members),'Link abc');
 assert.equal(auditTarget('member.removed','abcdefgh-1234',members),'Owner');
 assert.equal(auditTarget('future.action','raw',members),'raw');
});
