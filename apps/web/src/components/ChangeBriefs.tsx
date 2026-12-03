import { ChatCenteredText, FileText, Timer } from "@phosphor-icons/react";
import type { ChangeBrief } from "../models";

interface Props {
  briefs: ChangeBrief[];
}

export function ChangeBriefs({ briefs }: Props) {
  return (
    <section className="work-panel briefs-panel" aria-labelledby="briefs-heading">
      <div className="panel-heading">
        <div>
          <h1 id="briefs-heading">Weeks 6-10 change desk</h1>
          <p>These requests are intentionally unresolved. Evidence, trade-offs, and ownership are the work.</p>
        </div>
        <FileText aria-hidden="true" weight="duotone" className="panel-icon" />
      </div>
      <div className="brief-list">
        {briefs.map((brief) => (
          <details key={brief.id} className="brief-item">
            <summary>
              <span className="brief-week">Week {brief.week}</span>
              <span><strong>{brief.title}</strong><small>{brief.requester.name}, {brief.requester.role} (fictional)</small></span>
              <span className="brief-id">{brief.id}</span>
            </summary>
            <div className="brief-body">
              <p className="brief-request">{brief.request}</p>
              <div className="brief-columns">
                <div>
                  <h2>Constraints and decisions</h2>
                  <ul>{brief.constraints.map((item) => <li key={item}>{item}</li>)}</ul>
                  <h3>Still ambiguous</h3>
                  <ul>{brief.ambiguity.map((item) => <li key={item}>{item}</li>)}</ul>
                </div>
                <div>
                  <h2>Evidence expected</h2>
                  <ul>{brief.acceptanceEvidence.map((item) => <li key={item}>{item}</li>)}</ul>
                  <h3>Ownership seams</h3>
                  <ul>{brief.ownerSeams.map((item) => <li key={item}>{item}</li>)}</ul>
                </div>
              </div>
              <blockquote>
                <ChatCenteredText aria-hidden="true" weight="duotone" />
                <div><strong>Pushback to address</strong><p>{brief.pushback}</p></div>
              </blockquote>
              <div className="simulated-reply">
                <Timer aria-hidden="true" weight="duotone" />
                <div>
                  <strong>Deterministic delayed reply</strong>
                  <p>{brief.simulatedReply.body}</p>
                  <small>{brief.simulatedReply.from}; available after {brief.simulatedReply.availableAfterSeconds} seconds in a facilitated exercise. No message was sent.</small>
                </div>
              </div>
              {brief.stretch?.length ? (
                <details className="coaching-disclosure">
                  <summary>Stretch (optional)</summary>
                  <ul>{brief.stretch.map((item) => <li key={item}>{item}</li>)}</ul>
                </details>
              ) : null}
              <details className="coaching-disclosure">
                <summary>Show formative coaching</summary>
                <ul>{brief.formativeCoaching.map((item) => <li key={item}>{item}</li>)}</ul>
              </details>
              <p className="source-note">Source asset: <code>{brief.sourceFile}</code></p>
            </div>
          </details>
        ))}
      </div>
    </section>
  );
}
