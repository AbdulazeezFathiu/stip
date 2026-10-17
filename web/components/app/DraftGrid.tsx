import { Fragment, type ReactNode } from "react";
import { GroupTag } from "@/components/GroupTag";
import { GridValue, SignatureStrip } from "@/components/ConditionGrid";
import cg from "@/components/ConditionGrid.module.css";
import { groupTag, type Draft } from "@/lib/app-api";

const FLAG = /(\[(?:APPRAISER|INDEPENDENCE CONCERN):[^\]]*\])/;

/** Text with [APPRAISER: ...] flags in typed blue (DESIGN.md 5.5). */
export function Flagged({ text }: { text: string }) {
  return (
    <>
      {text.split(FLAG).map((part, i) =>
        FLAG.test(part) ? (
          <span key={i} className="flag">
            {part}
          </span>
        ) : (
          <Fragment key={i}>{part}</Fragment>
        ),
      )}
    </>
  );
}

function Response({ title, text }: { title: string; text: string }) {
  const paras = text.trim().split(/\n\s*\n/).filter((p) => p.trim());
  const out: ReactNode[] = [];
  paras.forEach((p, i) => {
    const lines = p.split("\n");
    if (lines.every((l) => l.trimStart().startsWith(">"))) {
      out.push(
        <blockquote key={i}>
          {lines.map((l, j) => (
            <Fragment key={j}>
              {j ? <br /> : null}
              <Flagged text={l.trimStart().slice(1).trim()} />
            </Fragment>
          ))}
        </blockquote>,
      );
      return;
    }
    out.push(
      <p key={i}>
        {i === 0 && title ? <strong>{title.replace(/\.$/, "")}. </strong> : null}
        {lines.map((l, j) => (
          <Fragment key={j}>
            {j ? <br /> : null}
            <Flagged text={l} />
          </Fragment>
        ))}
      </p>,
    );
  });
  return <>{out}</>;
}

/** A drafted reply in the condition grid, ending with the hatched value row and the blank signature strip. */
export function DraftGrid({ draft, label = "Drafted response, edit before signing" }: { draft: Draft; label?: string }) {
  return (
    <div>
      {draft.opening ? (
        <div className={cg.cgOpen}>
          <span className="t-label">Opening line</span>
          <Flagged text={draft.opening} />
        </div>
      ) : null}
      <div className={cg.cgHead} aria-hidden="true">
        <div className="t-label">No</div>
        <div className="t-label">Condition, as received</div>
        <div className="t-label">Group</div>
        <div className="t-label">{label}</div>
      </div>
      {draft.items.map((it, i) => (
        <div className={cg.cgRow} key={`${it.no}-${i}`}>
          <div className={cg.n}>{it.no}</div>
          <div className={cg.c}>
            <span className="vh">Condition: </span>
            {it.condition || "(see request)"}
          </div>
          <div className={cg.g}>
            <span className="vh">Group: </span>
            <GroupTag appraiserOnly={it.group === "independence"}>{groupTag(it)}</GroupTag>
          </div>
          <div className={cg.r}>
            <span className="vh">Drafted response: </span>
            <Response title={it.title} text={it.response} />
          </div>
        </div>
      ))}
      {draft.closing ? (
        <div className={cg.cgClose}>
          <span className="t-label">Closing line</span>
          <Flagged text={draft.closing} />
        </div>
      ) : null}
      <GridValue />
      <SignatureStrip />
    </div>
  );
}
