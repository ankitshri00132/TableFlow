import Link from "next/link";
import { ServiceStatus } from "@/components/service-status";

export default function Home() {
  return (
    <main id="main">
      <section className="hero" aria-labelledby="welcome-heading">
        <div>
          <p className="eyebrow">Juniper Table · A fictional dining experience</p>
          <h1 id="welcome-heading">Good food.<br />A little <em>connection.</em></h1>
          <p className="hero-copy">A place imagined for unhurried meals, familiar faces and another conversation around the table.</p>
          <Link className="button" href="/staff/login">Enter staff workspace <span aria-hidden="true">↗</span></Link>
        </div>
        <div className="hero-art" role="img" aria-label="An illustrated cream plate on a forest green table with juniper leaves">
          <span className="leaf" /><span className="leaf second" />
          <div className="table-disc"><div className="plate">j.</div></div>
          <span className="art-label">SOMETHING GOOD, TAKING SHAPE</span>
        </div>
      </section>
      <section className="foundation-strip" aria-label="Prototype status">
        <div><p className="eyebrow">The first chapter</p><strong>A connected foundation.</strong></div>
        <div>
          <p>This is a fictional restaurant prototype. This first milestone connects the public page, staff sign-in and authorized workspace. Menu and reservations are planned for later milestones.</p>
          <ServiceStatus />
        </div>
      </section>
    </main>
  );
}
