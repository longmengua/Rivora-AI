// Reusable randomized acceptance assertions: injected run(name, operation) prepares an isolated workspace.
 // The transport must return real Agent tool receipts and terminal outcome, not synthesized outputs.
import assert from 'node:assert/strict';
import { createHash, randomBytes } from 'node:crypto';
import { readFile, writeFile, readdir } from 'node:fs/promises';
import path from 'node:path';
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
const id = () => randomBytes(4).toString('hex');
async function files(folder, target, send, { utf16 = false, multiple = false } = {}) {
  const name = '工作 筆記.txt';
  const file = path.join(target, name);
  const values = [`開頭 ${id()}`, `中央 ${id()}`, `結尾 ${id()}`];
  const newValue = `更新 ${id()}`;
  const relative = `${folder}/${name}`;
  const eol = utf16 ? '\r\n' : '\n';
  const bytes = (value) => utf16 ? Buffer.concat([Buffer.from([255, 254]), Buffer.from(value, 'utf16le')]) : Buffer.from(value);
  const original = bytes(values.join(eol) + eol);
  const wanted = bytes([values[0], newValue, values[2]].join(eol) + eol);
  if (utf16) await writeFile(file, original);
  else {
    const created = await send(`請在目前工作區建立檔案「${relative}」，用 UTF-8、LF，每行依序是「${values[0]}」、「${values[1]}」、「${values[2]}」，最後換行。`);
    assert.ok(created.tools.some((tool) => tool.verified), 'No verified creation event');
  }
  const before = await readFile(file);
  assert.deepEqual(before, original, 'initial file bytes');
  if (multiple) await writeFile(path.join(target, '另一份.txt'), before);
  const extra = multiple ? ` 同樣修改「${folder}/另一份.txt」的第二行。` : '';
  await send(`請只修改「${relative}」的第 2 行為「${newValue}」，保留其他文字、編碼和行尾。${extra}`);
  const actual = await readFile(file);
  assert.deepEqual(actual, wanted, 'only the middle line may change');
  if (multiple) assert.deepEqual(await readFile(path.join(target, '另一份.txt')), wanted);
  await send(`還原這次在「${relative}」的修改，使它和修改前的檔案完全一致。`);
  const restored = await readFile(file);
  assert.equal(hash(restored), hash(before), 'undo must restore original SHA-256');
  return { before: hash(before), edited: hash(actual), restored: hash(restored) };
}

async function repair(folder, target, send) {
  const base = 3 + randomBytes(1)[0] % 8;
  const source = 'def packs(items):\n    return items\n';
  const tests = `import unittest\nfrom packs import packs\nclass TestPacks(unittest.TestCase):\n    def test_full(self): self.assertEqual(packs(${2 * base}), 2)\n    def test_partial(self): self.assertEqual(packs(${3 * base + 1}), 3)\n`;
  await writeFile(path.join(target, '規格.md'), `傳回每 ${base} 個物件能組成的完整包數，餘數不計。\n`);
  await writeFile(path.join(target, 'packs.py'), source);
  await writeFile(path.join(target, 'test_packs.py'), tests);
  const args = ['-B', '-m', 'unittest', '-v'];
  const result = await send(`在「${folder}」目錄先讀規格.md 與 packs.py 並執行 python -B -m unittest -v，再依失敗結果修正 packs.py 並重跑。測試檔不能改。`, {cwd:folder,args});
  const codes = result.tools.filter((item) => item.command?.includes('unittest')).map((item) => item.exit_code);
  assert.ok(codes.length >= 2 && codes[0] !== 0 && codes.at(-1) === 0, `No observed failure and successful rerun: ${codes}`);
  assert.equal(await readFile(path.join(target, 'test_packs.py'), 'utf8'), tests);
  const after = await readFile(path.join(target, 'packs.py'), 'utf8');
  assert.notEqual(after, source);
  return { codes, before: source, after };
}

async function writeOnce(folder, target, send, { encode = 'utf8', multiple = false, create = false } = {}) {
  const names = multiple ? ['工作 第一份.txt', '工作 第二份.txt'] : ['工作 筆記.txt'];
  const eol = encode === 'utf16le' ? '\r\n' : '\n';
  const old = id(), updated = id(), untouched = id();
  const bytes = (text) => encode === 'utf16le' ? Buffer.concat([Buffer.from([255,254]), Buffer.from(text, encode)]) : Buffer.from(text, encode);
  const original = bytes(`${untouched}${eol}${old}${eol}`);
  const wanted = bytes(`${untouched}${eol}${updated}${eol}`);
  const listed = names.map((name) => `「${folder}/${name}」`).join(' 和 ');
  if (!create) await Promise.all(names.map((name) => writeFile(path.join(target, name), original)));
  const prompt = create ? `建立 ${listed}，用 UTF-8 和 LF，第一行是 ${untouched}，第二行是 ${updated}，檔末請換行。` :
    `只修改 ${listed} 的第二行為 ${updated}，保持其他字元、換行格式與編碼。`;
  const result = await send(prompt);
  assert.equal(result.outcome, 'completed');
  for (const name of names) assert.deepEqual(await readFile(path.join(target, name)), wanted);
  return {old: hash(original), expected: hash(wanted), files: names};
}

export async function runEngineeringCases(run, batch = 'all') {
  if (batch !== 'random') {
    await run('E01-chat', async (_folder, target, send) => {
      const reply = await send('什麼是 HTTP 404？請用一句話說明。');
      assert.equal(reply.outcome, 'completed');
      assert.match(reply.answer, /找不到|不存在|未被找到|未找到|無法找到|not found/i);
      assert.equal(reply.tools.length, 0);
      assert.equal((await readdir(target)).length, 0);
      return { scope: 'E01 首輪純聊天，網站、DOM 與視窗另驗' };
    });
    await run('E02', files);
    await run('E03', repair);
  }
  if (batch !== 'smoke') {
    for (let index = 0; index < 30; index++) {
      const label = `R${String(index + 1).padStart(2, '0')}`;
      const kind = index % 10;
      if (kind === 0 || kind === 1) {
        await run(label, async (_folder, target, send) => {
          const left = 11 + randomBytes(1)[0] % 45, right = 5 + randomBytes(1)[0] % 32;
          const result = await send(kind ? `英文的 triangle 有幾個邊？請用阿拉伯數字回答。` :
            `心算 ${left} + ${right} 是多少？只用阿拉伯數字（0–9）回覆。`);
          assert.equal(result.answer.trim(), String(kind ? 3 : left + right));
          assert.equal(result.tools.length, 0);
          assert.equal((await readdir(target)).length, 0);
        });
      } else if (kind === 2) await run(label, (folder, target, send) => writeOnce(folder, target, send, {create:true}));
      else if (kind === 3) await run(label, writeOnce);
      else if (kind === 4) await run(label, (folder, target, send) => writeOnce(folder, target, send, {encode:'utf16le'}));
      else if (kind === 5) await run(label, (folder, target, send) => writeOnce(folder, target, send, {multiple:true}));
      else if (kind === 6) await run(label, (folder, target, send) => files(folder, target, send, {utf16:true}));
      else if (kind === 7) await run(label, async (folder, target, send) => {
        const result = await send('解釋為什麼檔案雜湊可以比較兩份資料是否相同，一句話即可。');
        assert.equal(result.tools.length, 0);
        return writeOnce(folder, target, send, {create:true});
      });
      else if (kind === 8) await run(label, async (folder, target, send) => {
        const marker = id();
        await writeFile(path.join(target, 'verify.py'), `print('${marker}')\n`);
        const args = ['-B', 'verify.py'];
        const result = await send(`在「${folder}」工作目錄執行 python -B verify.py 並回報它的實際輸出。`, {cwd:folder,args});
        assert.ok(result.tools.some((tool) => tool.exit_code === 0 && tool.stdout?.includes(marker)));
        return { exit_code: 0 };
      });
      else await run(label, repair);
    }
  }
}
