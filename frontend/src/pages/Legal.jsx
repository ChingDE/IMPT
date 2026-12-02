// src/pages/Legal.jsx — Privacy Policy and Terms of Service (NFR072-073)
// Keep these in step with the system: storage, providers, retention and sign-in rules.
import { useNavigate } from 'react-router-dom';

const Wrap = ({ title, children }) => {
  const nav = useNavigate();
  return (
    <div style={{ minHeight:'100vh', background:'var(--gray-50)', padding:'40px 20px' }}>
      <div style={{ maxWidth:800, margin:'0 auto', background:'#fff', borderRadius:12,
        padding:'40px 48px', boxShadow:'0 2px 16px rgba(0,0,0,.06)' }}>
        <div style={{ display:'flex', alignItems:'center', gap:16, marginBottom:32,
          paddingBottom:20, borderBottom:'1px solid var(--gray-200)' }}>
          <img src="/impt-logo.png" alt="IMPT logo" style={{ width:44, height:44, objectFit:'contain' }} />
          <div>
            <div style={{ fontSize:22, fontWeight:800, color:'var(--purple-mid)' }}>IMPT</div>
            <div style={{ fontSize:12, color:'var(--gray-400)' }}>NovaSoft · FEU Institute of Technology</div>
          </div>
        </div>
        <h1 style={{ fontSize:26, fontWeight:800, marginBottom:8, color:'var(--gray-900)' }}>{title}</h1>
        <p style={{ fontSize:13, color:'var(--gray-400)', marginBottom:32 }}>
          Last updated: {LAST_UPDATED}
        </p>
        {children}
        <div style={{ marginTop:40, paddingTop:20, borderTop:'1px solid var(--gray-200)',
          display:'flex', alignItems:'center', gap:16, flexWrap:'wrap' }}>
          <button className="btn btn-secondary btn-sm" onClick={()=>nav(-1)}>← Go Back</button>
          <button className="btn btn-secondary btn-sm" onClick={()=>nav('/login')}>Login</button>
          <div style={{ marginLeft:'auto', display:'flex', alignItems:'center', gap:10 }}>
            <span style={{ fontSize:11, textTransform:'uppercase', letterSpacing:'.06em', color:'var(--gray-400)' }}>Developed by</span>
            <img src="/novasoft-banner.png" alt="NovaSoft — Innovation Software" style={{ height:40, width:'auto' }} />
          </div>
        </div>
      </div>
    </div>
  );
};

const LAST_UPDATED = 'December 2, 2026';
const CONTACT_EMAIL = 'novasoft.impt@gmail.com';
const Mail = () => <a href={`mailto:${CONTACT_EMAIL}`} style={{color:'var(--purple-mid)'}}>{CONTACT_EMAIL}</a>;

const H = ({children}) => <h2 style={{fontSize:16,fontWeight:700,marginTop:28,marginBottom:8,color:'var(--gray-800)'}}>{children}</h2>;
const P = ({children}) => <p style={{fontSize:14,color:'var(--gray-600)',lineHeight:1.75,marginBottom:12}}>{children}</p>;
const Li = ({children}) => <li style={{fontSize:14,color:'var(--gray-600)',lineHeight:1.75,marginBottom:4}}>{children}</li>;

export function PrivacyContent() {
  return (
    <>
      <P>This Privacy Policy explains how IMPT (Intelligent Mutation Prioritization Tool) collects, uses and protects your personal information. IMPT was developed by NovaSoft at FEU Institute of Technology as an undergraduate capstone project and is offered as a free public demonstration. We handle personal information in accordance with Republic Act No. 10173, the Data Privacy Act of 2012 of the Philippines.</P>

      <H>1. Data We Collect</H>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li><strong>Registration data:</strong> first name, last name, email address, and organization name (optional)</Li>
        <Li><strong>Account credentials:</strong> your password, stored only as a one-way bcrypt hash, never in plain text</Li>
        <Li><strong>GitHub account (only if you link it):</strong> your GitHub username and a GitHub access token, which is encrypted before it is stored. It is used only to list your repositories and import the one you choose.</Li>
        <Li><strong>Usage data:</strong> your test session settings, the project files you upload or import, mutation testing results, and your notification preferences</Li>
        <Li><strong>Security data:</strong> the IP address and time of sign-ins and other security-relevant events</Li>
      </ul>
      <P>We do not collect payment information, government ID numbers, or sensitive personal information beyond what is listed above.</P>

      <H>2. How We Use Your Data</H>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li>To provide IMPT: running mutation tests on your projects and showing your results</Li>
        <Li>To send the emails the service needs: email verification, password resets, and the notifications you choose in My Profile (session complete, security alerts)</Li>
        <Li>To keep accounts secure and prevent unauthorized access</Li>
      </ul>

      <H>3. Data Storage and Security</H>
      <P>Account data and test results are stored in a PostgreSQL database hosted by Neon in Singapore. Uploaded project files are stored on IMPT's server on Google Cloud, also in Singapore. We use the following safeguards:</P>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li>All connections use HTTPS (TLS 1.2 or later)</Li>
        <Li>Passwords are hashed with bcrypt (work factor 12)</Li>
        <Li>GitHub access tokens are encrypted before they are stored</Li>
        <Li>The site signs you out after 30 minutes without activity, and every sign-in expires after 60 minutes regardless</Li>
        <Li>Changing or resetting your password signs your account out on every device</Li>
        <Li>Each project runs in an isolated container, and uploaded files are kept in a separate folder for each session</Li>
        <Li>Security-relevant events are logged with the time and IP address</Li>
      </ul>

      <H>4. Service Providers</H>
      <P>IMPT relies on the following service providers, which process data on our behalf only to provide their service:</P>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li><strong>Neon</strong> — hosts the database (Singapore)</Li>
        <Li><strong>Google Cloud</strong> — hosts the IMPT server, which runs the tests and stores uploaded files (Singapore)</Li>
        <Li><strong>Google (Gmail API)</strong> — sends IMPT's emails, so it handles your email address and the message</Li>
        <Li><strong>Vercel</strong> — hosts the IMPT website, so it receives standard request data such as your IP address</Li>
        <Li><strong>Google Fonts</strong> — serves the website's fonts, so it receives your IP address when the site loads</Li>
        <Li><strong>Cloudflare</strong> — provides DNS for the impt.it.com domain</Li>
        <Li><strong>GitHub</strong> — only if you link your GitHub account, to list and import your repositories</Li>
      </ul>
      <P>We do not sell, rent, or share your personal data with anyone else. Data may be disclosed only if required by Philippine law or a valid court order.</P>

      <H>5. Data Retention</H>
      <P>In accordance with the Data Privacy Act of 2012, personal data is retained for a maximum of five (5) years from the date of collection, or until you delete it or your account, whichever comes first.</P>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li>Five years after you register, your account is deleted automatically together with all its data: profile, sessions, results, security logs and uploaded files.</Li>
        <Li>Security log entries are deleted five years after they were recorded.</Li>
        <Li>Uploaded project files are deleted automatically 90 days after they were last uploaded or used in a test run. Deleting a session deletes its files right away.</Li>
        <Li>Deleting your account permanently deletes your account, sessions, results, security logs and uploaded files right away.</Li>
      </ul>

      <H>6. Your Rights</H>
      <P>Under RA 10173, you have the right to:</P>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li><strong>Access</strong> — request a copy of the personal data we hold about you</Li>
        <Li><strong>Correction</strong> — update your profile at any time in My Profile</Li>
        <Li><strong>Deletion</strong> — permanently delete your account and all associated data in <strong>My Profile → Danger Zone → Delete Account</strong></Li>
        <Li><strong>Object</strong> — object to how your data is processed by contacting us</Li>
        <Li><strong>Portability</strong> — download your results as CSV, HTML or JSON from any Results page, or ask us for a copy of your data</Li>
      </ul>
      <P>You can unlink GitHub at any time from the <strong>Import from GitHub</strong> tab when creating a test session. You can also revoke IMPT's access in your GitHub settings.</P>

      <H>7. Cookies and Browser Storage</H>
      <P>IMPT does not use advertising or tracking cookies, and loads no analytics or advertising scripts. It stores your sign-in token in your browser: in local storage if you choose "Keep me signed in", otherwise in session storage, which is cleared when you close the tab. If you choose "Remember me", your email address is also saved in local storage to pre-fill the sign-in form.</P>

      <H>8. Contact</H>
      <P>For privacy questions, data requests or complaints, email the NovaSoft team at <Mail /> or write to NovaSoft, FEU Institute of Technology, P. Paredes St., Sampaloc, Manila, Philippines. Adviser: Dr. Angelo C. Arguson.</P>

      <H>9. Changes to This Policy</H>
      <P>We may update this Privacy Policy when the system or applicable law changes. The date at the top of this page shows when it was last updated. Continued use of IMPT after a change means you accept the updated policy.</P>
    </>
  );
}

export function TermsContent() {
  return (
    <>
      <P>By registering for and using IMPT (Intelligent Mutation Prioritization Tool), you agree to these Terms of Service. Please read them carefully. If you do not agree, do not use IMPT.</P>

      <H>1. About IMPT</H>
      <P>IMPT is an undergraduate capstone project developed by NovaSoft at FEU Institute of Technology. It is offered free of charge as a public demonstration, so that anyone can try it on their own projects or on the included open-source projects.</P>

      <H>2. Acceptance of Terms</H>
      <P>These Terms are an agreement between you and NovaSoft / FEU Institute of Technology governing your use of IMPT. Using IMPT also means you accept the data practices described in our Privacy Policy.</P>

      <H>3. Permitted Use</H>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li>Trying out and evaluating IMPT</Li>
        <Li>Mutation testing and test quality assessment of software projects you have the right to use</Li>
        <Li>Learning about mutation testing</Li>
      </ul>

      <H>4. Prohibited Use</H>
      <P>You agree not to use IMPT to:</P>
      <ul style={{paddingLeft:20,marginBottom:12}}>
        <Li>Upload malicious code, malware, exploits, or any software designed to cause harm</Li>
        <Li>Attempt to circumvent authentication, authorization, or rate limiting</Li>
        <Li>Conduct denial-of-service attacks or deliberately overload the system</Li>
        <Li>Access, modify, or delete data belonging to other users</Li>
        <Li>Upload projects containing other people's personal information without their consent</Li>
        <Li>Use the system for commercial purposes without written permission</Li>
      </ul>

      <H>5. Account Responsibilities</H>
      <P>You are responsible for keeping your account credentials confidential and for all activity under your account. Tell us right away at <Mail /> if you suspect unauthorized access.</P>

      <H>6. Uploaded Content</H>
      <P>You keep ownership of all code and files you upload or import, and you confirm that you have the right to do so. You grant NovaSoft a limited license to process them only to run mutation testing for you. We do not inspect, share, or reproduce your code beyond what that requires. Uploaded files are deleted automatically 90 days after they were last uploaded or used in a test run, and right away when you delete the session or your account.</P>

      <H>7. Availability</H>
      <P>IMPT is provided on a best-effort basis, with no guaranteed uptime. It may be unavailable at times, and it may be changed or discontinued without notice. Test jobs run one at a time, so a new job may wait in a queue. Jobs run in the background and continue even if you close the page or lose your connection.</P>

      <H>8. Limitation of Liability</H>
      <P>IMPT is an academic prototype. NovaSoft and FEU Institute of Technology provide it "as is", without warranties of any kind. We are not liable for any loss, damage, or missed deadlines resulting from unavailability, incorrect results, or data loss. Do not use IMPT as the sole quality gate for production software releases.</P>

      <H>9. Account Termination</H>
      <P>We may suspend or terminate accounts that violate these Terms, abuse system resources, or engage in prohibited activities. You can delete your account at any time in <strong>My Profile → Danger Zone → Delete Account</strong>. Accounts are also deleted automatically, with all their data, five (5) years after registration, as described in the Privacy Policy.</P>

      <H>10. Governing Law</H>
      <P>These Terms are governed by the laws of the Republic of the Philippines. Any disputes are subject to the jurisdiction of Philippine courts.</P>

      <H>11. Contact</H>
      <P>Questions about these Terms can be sent to <Mail />.</P>
    </>
  );
}

export function PrivacyPolicy() {
  return <Wrap title="Privacy Policy"><PrivacyContent /></Wrap>;
}

export function TermsOfService() {
  return <Wrap title="Terms of Service"><TermsContent /></Wrap>;
}

// NFR085 — Maintenance mode page
export function MaintenancePage() {
  return (
    <div style={{ minHeight:'100vh', background:'var(--purple-mid)', display:'grid', placeItems:'center', padding:20 }}>
      <div style={{ textAlign:'center', color:'#fff' }}>
        <div style={{ width:104, height:104, borderRadius:'50%', background:'#fff', display:'grid',
          placeItems:'center', margin:'0 auto 24px', boxShadow:'0 4px 18px rgba(0,0,0,.18)' }}>
          <img src="/impt-logo.png" alt="IMPT logo" style={{ width:80, height:80, objectFit:'contain' }} />
        </div>
        <h1 style={{ fontSize:32, fontWeight:800, marginBottom:12 }}>Under Maintenance</h1>
        <p style={{ fontSize:16, opacity:.85, maxWidth:420, margin:'0 auto 24px', lineHeight:1.65 }}>
          IMPT is temporarily unavailable for scheduled maintenance. We'll be back shortly.
        </p>
        <div style={{ background:'rgba(255,255,255,.12)', borderRadius:10, padding:'16px 24px',
          display:'inline-block', fontSize:14, opacity:.9 }}>
          If you need urgent assistance, contact the NovaSoft team at FEU Institute of Technology.
        </div>
      </div>
    </div>
  );
}
