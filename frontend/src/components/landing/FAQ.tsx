import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

const faqs = [
  {
    question: "What programming languages are supported?",
    answer: "C and C++ source files and supported headers. Upload individual files or a ZIP, or select files from a connected public repository.",
  },
  {
    question: "How secure is my code during scanning?",
    answer: "Source files and reports are stored in private Supabase buckets, with authenticated access checks. Analysis runs on the server. Avoid uploading secrets or confidential code to this portfolio deployment.",
  },
  {
    question: "How does analysis detect vulnerabilities?",
    answer: "The hosted backend runs Flawfinder and Cppcheck. AI review is disabled. Static analysis can miss issues and produce false positives; verify findings before applying a fix.",
  },
];

const FAQ = () => {
  return (
    <section id="faq" className="py-24 scroll-mt-16 relative z-10">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16">
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">
            Frequently Asked Questions
          </h2>
          <p className="text-lg text-gray-400 max-w-2xl mx-auto">
            Everything you need to know about SecureGuard Pro
          </p>
        </div>

        {/* FAQ Accordion */}
        <div className="max-w-3xl mx-auto">
          <Accordion type="single" collapsible className="space-y-4">
            {faqs.map((faq, index) => (
              <AccordionItem
                key={index}
                value={`item-${index}`}
                className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl px-6"
              >
                <AccordionTrigger className="text-left hover:no-underline py-6 text-white [&>svg]:text-emerald-400">
                  <span className="text-lg font-medium">
                    {faq.question}
                  </span>
                </AccordionTrigger>
                <AccordionContent className="text-gray-400 pb-6">
                  {faq.answer}
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </div>
      </div>
    </section>
  );
};

export default FAQ;
