# Default Terms of Service and Privacy Policy Content

## How to Add Terms and Privacy Policy

1. Go to Django Admin: `http://localhost:8000/admin`
2. Navigate to **Accounts** section
3. Click **Terms of Service** → **Add Terms of Service**
4. Fill in the form:
   - **Title**: Terms of Service
   - **Version**: 1.0
   - **Is Active**: ✓ (check this)
   - **Effective Date**: Today's date
   - **Content**: Copy the content below

5. Repeat for **Privacy Policy**

---

## Sample Terms of Service Content

```html
<h2>1. Acceptance of Terms</h2>
<p>By accessing and using Mososi, you accept and agree to be bound by the terms and provision of this agreement.</p>

<h2>2. Use License</h2>
<p>Permission is granted to temporarily use Mososi for personal, non-commercial transitory viewing only. This is the grant of a license, not a transfer of title, and under this license you may not:</p>
<ul>
  <li>Modify or copy the materials</li>
  <li>Use the materials for any commercial purpose or for any public display</li>
  <li>Attempt to decompile or reverse engineer any software</li>
  <li>Remove any copyright or other proprietary notations</li>
</ul>

<h2>3. User Accounts</h2>
<p>You are responsible for maintaining the confidentiality of your account and password. You agree to accept responsibility for all activities that occur under your account.</p>

<h2>4. User Content</h2>
<p>You retain ownership of any content you post on Mososi. By posting content, you grant us a worldwide, non-exclusive, royalty-free license to use, reproduce, and distribute your content.</p>

<h2>5. Prohibited Activities</h2>
<p>You agree not to:</p>
<ul>
  <li>Violate any laws or regulations</li>
  <li>Infringe on intellectual property rights</li>
  <li>Harass, abuse, or harm other users</li>
  <li>Post spam or malicious content</li>
  <li>Impersonate others</li>
</ul>

<h2>6. Termination</h2>
<p>We reserve the right to terminate or suspend your account at any time for violations of these terms.</p>

<h2>7. Changes to Terms</h2>
<p>We reserve the right to modify these terms at any time. Continued use of Mososi after changes constitutes acceptance.</p>

<h2>8. Contact Information</h2>
<p>If you have questions about these Terms, please contact us at support@mososi.com</p>
```

---

## Sample Privacy Policy Content

```html
<h2>1. Information We Collect</h2>
<p>We collect information that you provide directly to us, including:</p>
<ul>
  <li>Name, email address, and username</li>
  <li>Profile information and preferences</li>
  <li>Content you post or share</li>
  <li>Messages and communications</li>
</ul>

<h2>2. How We Use Your Information</h2>
<p>We use the information we collect to:</p>
<ul>
  <li>Provide, maintain, and improve our services</li>
  <li>Process transactions and send related information</li>
  <li>Send technical notices and support messages</li>
  <li>Respond to your comments and questions</li>
  <li>Monitor and analyze trends and usage</li>
</ul>

<h2>3. Information Sharing</h2>
<p>We do not sell your personal information. We may share your information:</p>
<ul>
  <li>With your consent</li>
  <li>To comply with legal obligations</li>
  <li>To protect our rights and safety</li>
  <li>With service providers who assist us</li>
</ul>

<h2>4. Data Security</h2>
<p>We implement appropriate security measures to protect your personal information. However, no method of transmission over the internet is 100% secure.</p>

<h2>5. Your Rights</h2>
<p>You have the right to:</p>
<ul>
  <li>Access your personal information</li>
  <li>Correct inaccurate information</li>
  <li>Delete your account and data</li>
  <li>Opt-out of certain communications</li>
</ul>

<h2>6. Cookies and Tracking</h2>
<p>We use cookies and similar technologies to track activity and hold certain information. You can instruct your browser to refuse cookies.</p>

<h2>7. Children's Privacy</h2>
<p>Our service is not intended for children under 13. We do not knowingly collect personal information from children.</p>

<h2>8. Changes to This Policy</h2>
<p>We may update this Privacy Policy from time to time. We will notify you of any changes by posting the new policy on this page.</p>

<h2>9. Contact Us</h2>
<p>If you have questions about this Privacy Policy, please contact us at privacy@mososi.com</p>
```

---

## Notes

- **HTML is supported** in the content field - you can use headings, lists, links, etc.
- **Only one active version** should exist at a time - the system automatically deactivates others when you activate a new one
- **Version tracking** helps you maintain a history of changes
- **Effective date** shows when the terms/policy become active

## URLs

- Terms of Service: `/accounts/terms/`
- Privacy Policy: `/accounts/privacy/`

These are automatically linked in the registration form.

