"""
CLI entry point for Intelligent CV Builder.
Generates tailored CVs from job offers using Azure OpenAI.
"""

import argparse
import logging
import sys
from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

# Importar el builder inteligente
sys.path.insert(0, str(Path(__file__).parent / "src"))
from intelligent_cv_builder import IntelligentCVBuilder


def main():
    parser = argparse.ArgumentParser(
        description="Intelligent CV Builder - Generates tailored CVs from job offers using Azure OpenAI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:

  # Check compatibility with a job offer
  python main_intelligent.py job_offers/offer.txt --check-compatibility

  # Generate a CV for a specific offer
  python main_intelligent.py job_offers/offer.txt --output outputs/cv_company.md

  # Generate CV as Markdown and PDF
  python main_intelligent.py job_offers/offer.txt --pdf

  # Use the faster deployment (--model nano)
  python main_intelligent.py job_offers/offer.txt --model nano --verbose

  # Interactive mode: paste offer text directly
  python main_intelligent.py --interactive
        """
    )
    
    parser.add_argument(
        "job_offer",
        nargs="?",
        help="Path to the job offer text file (or use --interactive)"
    )

    parser.add_argument(
        "--profile",
        default="data/profile.json",
        help="Path to your profile JSON file (default: data/profile.json)"
    )

    parser.add_argument(
        "--output",
        "-o",
        help="Output path for the generated CV (default: outputs/<offer-name>/cv.md)"
    )

    parser.add_argument(
        "--model",
        choices=["nano", "mini"],
        default="mini",
        help="Deployment to use: nano (fast) or mini (better quality, default)"
    )

    parser.add_argument(
        "--check-compatibility",
        "-c",
        action="store_true",
        help="Only check compatibility — do not generate the CV"
    )

    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Also generate a PDF version of the CV (requires markdown and weasyprint)"
    )

    parser.add_argument(
        "--pdf-only",
        action="store_true",
        help="Convert existing Markdown files to PDF without regenerating content"
    )

    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="Interactive mode: paste the job offer text directly"
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed progress information"
    )
    
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(message)s",
    )
    
    # Validate input
    if not args.interactive and not args.job_offer:
        parser.error("Provide a job offer file or use --interactive")

    # Azure OpenAI config — loaded from .env
    AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    if not AZURE_ENDPOINT or not API_KEY:
        print("❌ Error: AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY must be set in .env")
        sys.exit(1)

    deployment_map = {
        "mini": os.getenv("AZURE_OPENAI_DEPLOYMENT_DEFAULT", "gpt-4o"),
        "nano": os.getenv("AZURE_OPENAI_DEPLOYMENT_FAST", "gpt-4o-mini"),
    }
    deployment_name = deployment_map[args.model]
    
    if args.verbose:
        print("="*60)
        print("INTELLIGENT CV BUILDER")
        print("="*60)
        print(f"Deployment: {deployment_name}")
        print(f"Profile:    {args.profile}")
        print("="*60 + "\n")
    
    # Crear builder
    try:
        builder = IntelligentCVBuilder(
            profile_path=args.profile,
            azure_endpoint=AZURE_ENDPOINT,
            api_key=API_KEY,
            deployment_name=deployment_name
        )
    except Exception as e:
        print(f"❌ Failed to initialise builder: {e}")
        sys.exit(1)
    
    # Cargar oferta de trabajo
    if args.interactive:
        print("📋 Interactive mode — paste the job offer text below")
        print("   (End input with Ctrl+D on Linux/Mac or Ctrl+Z on Windows)\n")
        job_offer_text = sys.stdin.read()
        job_offer_name = "interactive_offer"
    else:
        job_offer_path = Path(args.job_offer)
        if not job_offer_path.exists():
            print(f"❌ File not found: {args.job_offer}")
            sys.exit(1)
        job_offer_text = job_offer_path.read_text(encoding='utf-8')
        job_offer_name = job_offer_path.stem
        if args.verbose:
            print(f"📄 Offer loaded from: {args.job_offer}\n")
    
    # Crear directorio de salida basado en el nombre de la oferta
    output_base_dir = Path("outputs") / job_offer_name
    output_base_dir.mkdir(parents=True, exist_ok=True)
    
    # Modo PDF-only: solo convertir archivos existentes
    if args.pdf_only:
        print("📄 PDF-only mode: converting existing Markdown files...\n")

        cv_md = output_base_dir / "cv.md"
        plan_md = output_base_dir / "plan.md"

        converted = False

        if cv_md.exists():
            try:
                print("🔄 Converting CV to PDF...")
                cv_pdf = builder.markdown_to_pdf(
                    markdown_path=str(cv_md),
                    pdf_path=str(output_base_dir / "cv.pdf"),
                    verbose=args.verbose
                )
                print(f"   ✅ CV PDF: {cv_pdf}")
                converted = True
            except Exception as e:
                print(f"   ❌ Error converting CV: {e}")
        else:
            print(f"   ⚠️  Not found: {cv_md}")

        if plan_md.exists():
            try:
                print(f"\n🔄 Converting plan to PDF...")
                plan_pdf = builder.markdown_to_pdf(
                    markdown_path=str(plan_md),
                    pdf_path=str(output_base_dir / "plan.pdf"),
                    verbose=args.verbose
                )
                print(f"   ✅ Plan PDF: {plan_pdf}")
                converted = True
            except Exception as e:
                print(f"   ❌ Error converting plan: {e}")
        else:
            print(f"   ⚠️  Not found: {plan_md}")

        if not converted:
            print(f"\n❌ No Markdown files found in: {output_base_dir}")
            sys.exit(1)

        print(f"\n✅ Conversion complete")
        sys.exit(0)
    
    # Análisis de compatibilidad
    if args.verbose or args.check_compatibility:
        print("🔍 Checking compatibility with your profile...\n")

    try:
        compatibility = builder.get_compatibility_score(
            job_offer_text,
            verbose=args.verbose or args.check_compatibility
        )
    except Exception as e:
        print(f"❌ Error checking compatibility: {e}")
        compatibility = {"overall_score": 50, "recommendation": "consider"}
    
    # Si solo se pidió compatibilidad, terminar aquí
    if args.check_compatibility:
        recommendation = compatibility.get('recommendation', 'unknown')
        score = compatibility.get('overall_score', 0)
        
        if recommendation == 'apply' and score >= 80:
            print("\n✅ RECOMENDACIÓN: APLICAR - Alta compatibilidad")
        elif recommendation == 'apply' or recommendation == 'consider':
            print("\n⚠️  RECOMENDACIÓN: CONSIDERAR - Compatibilidad moderada")
        else:
            print("\n❌ RECOMENDACIÓN: SKIP - Baja compatibilidad")
        
        sys.exit(0)
    
    # Generar CV
    score = compatibility.get('overall_score', 0)
    if score < 50 and not args.verbose:
        print(f"\n⚠️  Low compatibility score ({score}/100)")
        print("   Generate the CV anyway? (y/N): ", end='')
        response = input().strip().lower()
        if response not in ['y', 'yes']:
            print("Cancelled.")
            sys.exit(0)
    
    if args.verbose:
        print("\n📝 Generating tailored CV...\n")

    try:
        result = builder.build_intelligent_cv(
            job_offer_text=job_offer_text,
            output_dir=output_base_dir,
            verbose=args.verbose
        )

        cv_path = result['output_path']
        cv_content = result['cv_markdown']

        print(f"\n✅ CV generated successfully!")
        print(f"   📄 Markdown: {cv_path}")
        print(f"   📊 Compatibility:  {score}/100")
        print(f"   📏 Length: {len(cv_content)} characters")

        # Generar PDF si se solicitó
        if args.pdf:
            try:
                pdf_path = builder.markdown_to_pdf(
                    markdown_path=str(cv_path),
                    pdf_path=str(output_base_dir / "cv.pdf"),
                    verbose=args.verbose,
                )
                print(f"   📕 PDF: {pdf_path}")
            except Exception as pdf_err:
                print(f"   ⚠️  PDF no generado: {pdf_err}")

        print()  # Línea en blanco final
        
        # Mostrar preview si verbose
        if args.verbose:
            print("="*60)
            print("CV PREVIEW:")
            print("="*60)
            lines = cv_content.split('\n')
            for line in lines[:30]:
                print(line)
            if len(lines) > 30:
                print(f"\n... ({len(lines) - 30} more lines) ...\n")
            print("="*60)

    except Exception as e:
        print(f"\n❌ Error generating CV: {e}")
        import traceback
        if args.verbose:
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
