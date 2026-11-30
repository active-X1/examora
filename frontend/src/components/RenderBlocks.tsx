import type { Block } from '../types/api'

/** Renders structured content as plain React text (never raw HTML). Maths is shown as text until a renderer is chosen. */
export default function RenderBlocks({ blocks }: { blocks: Block[] }) {
  return (
    <>
      {blocks.map((b, i) => {
        switch (b.type) {
          case 'paragraph':
            return <p key={i} className="leading-7">{b.text}</p>
          case 'math':
            return <p key={i} className="font-mono leading-7">{b.text}</p>
          case 'table':
            return (
              <div key={i} className="overflow-x-auto">
                <table className="my-2 border-collapse text-sm">
                  <tbody>
                    {b.rows.map((row, r) => (
                      <tr key={r}>{row.map((cell, c) => <td key={c} className="border border-slate-300 px-2 py-1">{cell}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          case 'image':
            // TODO(assets): resolve asset references through a protected asset endpoint.
            return <p key={i} className="text-sm italic text-slate-500">[Image: {b.alt}]</p>
        }
      })}
    </>
  )
}
