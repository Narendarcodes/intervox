import { redirect } from "next/navigation";

// The site root has nothing for a visitor; candidates arrive on /i/<token> links.
export default function Home() {
  redirect("/recruiter/sign-in");
}
